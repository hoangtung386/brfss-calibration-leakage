"""Summary tables quoted in the manuscript, written to results/tables/.

Every number in paper/manuscript.md comes from one of these outputs:
  paper_calibration_states.csv  15-fold means: AUROC in/cf/test, ECE in/cf/test
  paper_ranking.csv             test and in-sample validation AUROC per model
  paper_subgroups.csv           slope, intercept, ECE per group (seed mean)
  paper_endpoints.csv           E1, E2, E3 per seed (from endpoints.json)
  paper_b2_states.csv           endpoint B2: OOF GECE, mean over seeds
  paper_b2_states_by_seed.csv   endpoint B2 per seed
"""

import argparse
from glob import glob

import pandas as pd

from _common import ROOT
from diabetes.io import read_json, write_table
from diabetes.metrics.calibration import ece
from diabetes.metrics.fairness import GroupEce

GECE_FACTORS = ["income_group", "education_group", "age_group"]


def calibration_states(tables) -> pd.DataFrame:
    t = pd.read_csv(tables / "calibration_inflation.csv")
    cols = [
        "in_auroc",
        "cf_auroc",
        "test_auroc",
        "in_ece",
        "cf_ece",
        "test_ece",
        "in_logloss",
        "cf_logloss",
        "test_logloss",
    ]
    out = t.groupby(["model", "state"])[cols].mean().reset_index()
    raw = out[out["state"] == "raw"].set_index("model")
    out["in_minus_raw"] = out["in_auroc"] - out["model"].map(raw["in_auroc"])
    out["cf_minus_raw"] = out["cf_auroc"] - out["model"].map(raw["cf_auroc"])
    out["in_minus_cf"] = out["in_auroc"] - out["cf_auroc"]
    return out.round(5)


def ranking(tables) -> pd.DataFrame:
    """Selected state per model: in-sample validation and test AUROC."""
    cal = calibration_states(tables)
    fold = pd.read_csv(tables / "fold_summary.csv")[
        [
            "model",
            "auroc_mean",
            "auroc_std",
            "brier_mean",
            "sens80_sensitivity_mean",
        ]
    ]
    chosen = []
    for model, part in cal.groupby("model"):
        state = "raw" if model == "ordcal" else "isotonic_cell"
        row = part[part["state"] == state].iloc[0]
        chosen.append(
            {
                "model": model,
                "state": state,
                "validation_auroc_in_sample": row["in_auroc"],
                "test_auroc": row["test_auroc"],
            }
        )
    out = pd.DataFrame(chosen).merge(fold, on="model", how="left")
    return out.round(5)


def subgroups(tables) -> pd.DataFrame:
    s = pd.read_csv(tables / "subgroup_calibration.csv")
    out = (
        s.groupby(["model", "factor", "group"])
        .agg(
            n=("n", "first"),
            n_pos=("n_pos", "first"),
            slope=("slope", "mean"),
            slope_sd=("slope", "std"),
            intercept=("intercept", "mean"),
            ece=("ece", "mean"),
            o_e=("o_e", "mean"),
        )
        .reset_index()
    )
    return out.round(5)


def b2_states(predictions_dir):
    """Endpoint B2: out-of-fold GECE of every model and state, per seed.

    Uses the test predictions of each frozen refit. Rows are scored once per
    seed (229,474 rows), so GECE is computed on the pooled out-of-fold rows.
    """
    cols = ["seed", "model", "state", "y", "p", *GECE_FACTORS]
    rows = []
    for f in sorted(glob(str(predictions_dir / "*.parquet"))):
        df = pd.read_parquet(f, columns=cols)
        for (seed, model, state), part in df.groupby(
            ["seed", "model", "state"]
        ):
            y = part["y"].to_numpy()
            p = part["p"].to_numpy()
            gece = GroupEce(part[GECE_FACTORS], GECE_FACTORS, y)
            rows.append(
                {
                    "model": model,
                    "state": state,
                    "seed": seed,
                    "gece": gece(y, p),
                    "ece_overall": ece(y, p, 10),
                }
            )
    per_seed = pd.DataFrame(rows).round(5)
    return per_seed, summarise_b2(per_seed)


def summarise_b2(per_seed: pd.DataFrame) -> pd.DataFrame:
    """Mean and SD over seeds of the per-seed GECE and overall ECE."""
    out = (
        per_seed.groupby(["model", "state"])
        .agg(
            gece_mean=("gece", "mean"),
            gece_sd=("gece", "std"),
            ece_overall_mean=("ece_overall", "mean"),
        )
        .reset_index()
    )
    return out.round(5)


def endpoints(results) -> pd.DataFrame:
    report = read_json(results / "endpoints.json")
    rows = []
    for seed, v in report["per_seed"].items():
        row = {
            "seed": int(seed),
            "comparator": v["comparator"],
            "gece_ordcal": v["gece_ordcal"],
            "gece_comparator": v["gece_comparator"],
        }
        for e in ("E1", "E2", "E3"):
            row[f"{e}_diff"] = v[e]["diff"]
            row[f"{e}_low"] = v[e]["low"]
            row[f"{e}_high"] = v[e]["high"]
            row[f"{e}_pass"] = v[e]["pass"]
        rows.append(row)
    return pd.DataFrame(rows).round(5)


def main() -> None:
    argparse.ArgumentParser(description=__doc__).parse_args()
    results = ROOT / "results"
    tables = results / "tables"
    b2_by_seed, b2_summary = b2_states(results / "predictions")
    outputs = {
        "paper_calibration_states.csv": calibration_states(tables),
        "paper_ranking.csv": ranking(tables),
        "paper_subgroups.csv": subgroups(tables),
        "paper_endpoints.csv": endpoints(results),
        "paper_b2_states.csv": b2_summary,
        "paper_b2_states_by_seed.csv": b2_by_seed,
    }
    for name, df in outputs.items():
        write_table(df, tables / name)
        print(f"== {name}")
        print(df.to_string(index=False))


if __name__ == "__main__":
    main()
