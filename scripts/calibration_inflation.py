"""How much does a calibration state inflate the scores it was fitted on?

For every frozen (model, seed, fold) configuration, refit once, then score
each calibration state three ways:

  in-sample   fit the calibrator on all validation rows, score those rows
  cross-fit   fit on one half of validation, score the other half (both ways)
  test        fit on all validation rows, score the held-out fold

The gap between in-sample and cross-fit is the inflation that a selection
rule sees when it picks a state on the rows that state was fitted to.
"""

import argparse

import numpy as np
import pandas as pd

from _common import ROOT
from diabetes.calibration import STATES, StateCalibrator
from diabetes.data.groups import cell_index
from diabetes.data.splits import make_folds
from diabetes.experiments.fold import inner_split
from diabetes.experiments.runner import load_dataset
from diabetes.io import load_yaml, read_json, write_table
from diabetes.metrics.calibration import ece, logloss, slope_intercept
from diabetes.metrics.discrimination import auroc
from diabetes.models.registry import build_model


def fit_once(data, spec, protocol, name, seed, fold, record):
    folds = make_folds(
        data.y, data.signatures, protocol["n_splits"], seed
    )
    fit_idx, test_idx = folds[fold]
    X_fit = data.X.iloc[fit_idx].reset_index(drop=True)
    y_fit = data.y[fit_idx]
    groups_fit = data.signatures[fit_idx]
    tr, va = inner_split(y_fit, groups_fit, protocol, seed)
    X_tr, y_tr = X_fit.iloc[tr], y_fit[tr]
    X_va = X_fit.iloc[va].reset_index(drop=True)
    y_va = y_fit[va]
    groups_va = groups_fit[va]
    model = build_model(
        name,
        seed,
        **{**spec.get("params", {}), **record["params"]},
    )
    model.fit(X_tr, y_tr, X_va, y_va)
    X_test = data.X.iloc[test_idx]
    return {
        "model": model,
        "p_va": model.predict_proba(X_va),
        "y_va": y_va,
        "cells_va": cell_index(X_va),
        "groups_va": groups_va,
        "p_test": model.predict_proba(X_test),
        "y_test": data.y[test_idx],
        "cells_test": cell_index(X_test),
    }


def score(y, p, n_bins):
    slope, intercept = slope_intercept(y, p)
    return {
        "auroc": auroc(y, p),
        "ece": ece(y, p, n_bins=n_bins),
        "logloss": logloss(y, p),
        "slope": slope,
        "intercept": intercept,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--models", nargs="*", default=None)
    parser.add_argument(
        "--out", default=str(ROOT / "results" / "tables")
    )
    args = parser.parse_args()

    protocol = load_yaml(ROOT / "configs" / "protocol.yaml")
    data = load_dataset(ROOT, protocol)
    n_bins = protocol["ece"]["n_bins"]
    cell_min = protocol["calibration"]["cell_min_rows"]
    names = args.models or list(protocol["models"])
    rows = []
    for name in names:
        spec = load_yaml(ROOT / "configs" / "models" / f"{name}.yaml")
        states = ("raw",) if name == "ordcal" else STATES
        for seed in protocol["seeds"]:
            for fold in range(protocol["n_splits"]):
                stem = f"{name}_s{seed}_f{fold}"
                record = read_json(
                    ROOT / "results" / "selection" / f"{stem}.json"
                )
                got = fit_once(
                    data, spec, protocol, name, seed, fold, record
                )
                p_va, y_va = got["p_va"], got["y_va"]
                cells_va = got["cells_va"]
                half = inner_split(
                    y_va, got["groups_va"], protocol, seed
                )
                for state in states:
                    cal_in = StateCalibrator(state, cell_min).fit(
                        p_va, y_va, cells_va
                    )
                    p_in = cal_in.predict(p_va, cells_va)
                    if state == "raw":
                        p_cf = p_in
                    else:
                        p_cf = np.empty_like(p_in)
                        for a, b in (half, half[::-1]):
                            cal = StateCalibrator(state, cell_min).fit(
                                p_va[a], y_va[a], cells_va[a]
                            )
                            p_cf[b] = cal.predict(
                                p_va[b], cells_va[b]
                            )
                    p_test = cal_in.predict(
                        got["p_test"], got["cells_test"]
                    )
                    rows.append(
                        {
                            "model": name,
                            "seed": seed,
                            "fold": fold,
                            "state": state,
                            **{
                                f"in_{k}": v
                                for k, v in score(
                                    y_va, p_in, n_bins
                                ).items()
                            },
                            **{
                                f"cf_{k}": v
                                for k, v in score(
                                    y_va, p_cf, n_bins
                                ).items()
                            },
                            **{
                                f"test_{k}": v
                                for k, v in score(
                                    got["y_test"], p_test, n_bins
                                ).items()
                            },
                        }
                    )
                print(f"{stem} done", flush=True)
    table = pd.DataFrame(rows)
    write_table(table, f"{args.out}/calibration_inflation.csv")
    summary = (
        table.groupby(["model", "state"])[
            ["in_auroc", "cf_auroc", "test_auroc", "in_ece", "cf_ece"]
        ]
        .mean()
        .round(5)
    )
    print(summary.to_string())


if __name__ == "__main__":
    main()
