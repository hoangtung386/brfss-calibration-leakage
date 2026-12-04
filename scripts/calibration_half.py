"""Sample-size control for the in-sample calibration inflation.

Question: is the gap between in-sample and cross-fit AUROC caused by the
calibrator seeing the full validation set rather than half of it? Cross-fit
fits on half of validation, so its isotonic cells are smaller and coarser.
If the same cell shrinkage alone inflates the score, the gap is a sample
size effect. If not, it is leakage.

For every frozen (model, seed, fold) configuration, refit once, then score
each calibration state four ways:

  in      fit on all validation rows, score those rows
  half    fit on half A of validation, score half A (same rows as the fit)
  cf      fit on half A, score half B; and the reverse. Two-way cross-fit,
          identical to calibration_inflation.py
  test    fit on all validation rows, score the held-out fold

``rawA`` is the uncalibrated AUROC on half A. It is the reference for
``half``: the inflation at half size is ``half_auroc - rawA_auroc``, and the
inflation at full size is ``in_auroc - raw_auroc``.

Only the four baselines run. ORDCAL has no post-hoc calibrator.
"""

import argparse

import numpy as np
import pandas as pd

from _common import ROOT
from calibration_inflation import fit_once, score
from diabetes.calibration import STATES, StateCalibrator
from diabetes.experiments.fold import inner_split
from diabetes.experiments.runner import load_dataset
from diabetes.io import load_yaml, read_json, write_table
from diabetes.metrics.discrimination import auroc


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--models", nargs="*", default=None)
    parser.add_argument("--out", default=str(ROOT / "results" / "tables"))
    args = parser.parse_args()

    protocol = load_yaml(ROOT / "configs" / "protocol.yaml")
    data = load_dataset(ROOT, protocol)
    n_bins = protocol["ece"]["n_bins"]
    cell_min = protocol["calibration"]["cell_min_rows"]
    names = args.models or [m for m in protocol["models"] if m != "ordcal"]
    rows = []
    for name in names:
        spec = load_yaml(ROOT / "configs" / "models" / f"{name}.yaml")
        for seed in protocol["seeds"]:
            for fold in range(protocol["n_splits"]):
                stem = f"{name}_s{seed}_f{fold}"
                record = read_json(
                    ROOT / "results" / "selection" / f"{stem}.json"
                )
                got = fit_once(data, spec, protocol, name, seed, fold, record)
                p_va, y_va = got["p_va"], got["y_va"]
                cells_va = got["cells_va"]
                a, b = inner_split(y_va, got["groups_va"], protocol, seed)
                rawA = auroc(y_va[a], p_va[a])
                for state in STATES:
                    cal_in = StateCalibrator(state, cell_min).fit(
                        p_va, y_va, cells_va
                    )
                    p_in = cal_in.predict(p_va, cells_va)
                    cal_a = StateCalibrator(state, cell_min).fit(
                        p_va[a], y_va[a], cells_va[a]
                    )
                    p_half = cal_a.predict(p_va[a], cells_va[a])
                    p_cf = np.empty_like(p_in)
                    if state == "raw":
                        p_cf = p_in
                    else:
                        for s, t in ((a, b), (b, a)):
                            cal = StateCalibrator(state, cell_min).fit(
                                p_va[s], y_va[s], cells_va[s]
                            )
                            p_cf[t] = cal.predict(p_va[t], cells_va[t])
                    p_test = cal_in.predict(got["p_test"], got["cells_test"])
                    rows.append(
                        {
                            "model": name,
                            "seed": seed,
                            "fold": fold,
                            "state": state,
                            "rawA_auroc": rawA,
                            **{
                                f"in_{k}": v
                                for k, v in score(y_va, p_in, n_bins).items()
                            },
                            **{
                                f"half_{k}": v
                                for k, v in score(
                                    y_va[a], p_half, n_bins
                                ).items()
                            },
                            **{
                                f"cf_{k}": v
                                for k, v in score(y_va, p_cf, n_bins).items()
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
    write_table(table, f"{args.out}/calibration_half.csv")
    summary = (
        table.groupby(["model", "state"])[
            [
                "rawA_auroc",
                "in_auroc",
                "half_auroc",
                "cf_auroc",
                "test_auroc",
            ]
        ]
        .mean()
        .round(5)
    )
    print(summary.to_string())


if __name__ == "__main__":
    main()
