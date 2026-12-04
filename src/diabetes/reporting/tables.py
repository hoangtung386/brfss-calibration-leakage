"""Tables built only from files in ``results/`` (protocol sec. 8)."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from diabetes.io import read_results, write_table
from diabetes.metrics.calibration import (
    brier,
    ece,
    observed_expected,
    slope_intercept,
)
from diabetes.metrics.discrimination import auprc, auroc
from diabetes.metrics.fairness import GroupEce, group_table

SUBGROUP_FACTORS = (
    "income_group",
    "education_group",
    "age_group",
    "sex_group",
)
ABLATION_MODELS = ("ordcal", "ordcal_nopen", "ordcal_noord", "ordcal_noint")
GECE_FACTORS = ("income_group", "education_group", "age_group")


def fold_table(metrics: pd.DataFrame) -> pd.DataFrame:
    """Mean and standard deviation over all folds and seeds, per model."""
    cols = [
        c
        for c in metrics.columns
        if c not in {"run_id", "model", "seed", "fold"}
        and not c.endswith("_threshold")
        and metrics[c].dtype != object
    ]
    summary = metrics.groupby("model")[cols].agg(["mean", "std"])
    summary.columns = [f"{m}_{s}" for m, s in summary.columns]
    return summary.reset_index()


def oof_table(predictions: pd.DataFrame) -> pd.DataFrame:
    """Pooled OOF metrics for each model, state and seed."""
    rows = []
    for keys, part in predictions.groupby(["model", "state", "seed"]):
        model, state, seed = keys
        y, p = part["y"].to_numpy(), part["p"].to_numpy()
        slope, intercept = slope_intercept(y, p)
        rows.append(
            {
                "model": model,
                "state": state,
                "selected": bool(part["selected"].iloc[0]),
                "seed": seed,
                "n": len(y),
                "auroc": auroc(y, p),
                "auprc": auprc(y, p),
                "brier": brier(y, p),
                "ece": ece(y, p),
                "slope": slope,
                "intercept": intercept,
                "o_e": observed_expected(y, p),
            }
        )
    return pd.DataFrame(rows)


def subgroup_table(predictions: pd.DataFrame) -> pd.DataFrame:
    """Per-group calibration on pooled OOF rows of the selected states."""
    selected = predictions[predictions["selected"]]
    parts = []
    for keys, part in selected.groupby(["model", "seed"]):
        model, seed = keys
        table = group_table(
            part["y"].to_numpy(),
            part["p"].to_numpy(),
            part[list(SUBGROUP_FACTORS)],
            SUBGROUP_FACTORS,
        )
        table.insert(0, "seed", seed)
        table.insert(0, "model", model)
        parts.append(table)
    return pd.concat(parts, ignore_index=True)


def ablation_table(predictions: pd.DataFrame) -> pd.DataFrame:
    """ORDCAL and its three ablations (protocol sec. 8), selected state.

    One row per model and seed, then mean and sd over seeds. GECE is the
    worst-group ECE of the pooled OOF rows of that seed (sec. 7.1, 7.3).
    """
    part = predictions[
        predictions["model"].isin(ABLATION_MODELS) & predictions["selected"]
    ]
    rows = []
    for (model, seed), frame in part.groupby(["model", "seed"]):
        y, p = frame["y"].to_numpy(), frame["p"].to_numpy()
        labels = frame[list(GECE_FACTORS)].reset_index(drop=True)
        gece = GroupEce(labels, GECE_FACTORS, y)
        rows.append(
            {
                "model": model,
                "seed": seed,
                "auroc": auroc(y, p),
                "auprc": auprc(y, p),
                "brier": brier(y, p),
                "ece": ece(y, p),
                "gece": gece(y, p),
                "o_e": observed_expected(y, p),
            }
        )
    table = pd.DataFrame(rows)
    metrics = ["auroc", "auprc", "brier", "ece", "gece", "o_e"]
    summary = table.groupby("model")[metrics].agg(["mean", "std"]).round(5)
    summary.columns = [f"{m}_{s}" for m, s in summary.columns]
    return summary.reset_index()


def build_tables(out_dir: str | Path) -> list[Path]:
    """Write the summary tables under ``results/tables``."""
    out_dir = Path(out_dir)
    metrics = read_results(out_dir / "metrics", "*.csv")
    predictions = read_results(out_dir / "predictions", "*.parquet")
    tables = out_dir / "tables"
    return [
        write_table(fold_table(metrics), tables / "fold_summary.csv"),
        write_table(oof_table(predictions), tables / "oof_summary.csv"),
        write_table(
            subgroup_table(predictions), tables / "subgroup_calibration.csv"
        ),
        write_table(
            ablation_table(predictions), tables / "ablation_summary.csv"
        ),
    ]
