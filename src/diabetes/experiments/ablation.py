"""ORDCAL ablations (protocol sec. 4.1d).

Each ablation reuses the config chosen for full ORDCAL in the same fold and
changes one component. It is refit with early stopping on the same
validation rows, and no search is run.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd

from diabetes.calibration import StateCalibrator
from diabetes.data.splits import make_folds
from diabetes.experiments.evaluate import predict_test
from diabetes.experiments.fold import FoldFit, inner_split
from diabetes.experiments.runner import Dataset, selection_record
from diabetes.io import load_yaml, read_json, write_json, write_table
from diabetes.metrics.calibration import logloss
from diabetes.metrics.discrimination import auroc
from diabetes.models.registry import build_model

OVERRIDES: dict[str, dict[str, Any]] = {
    "ordcal_nopen": {"lam": 0.0},
    "ordcal_noord": {"encoding": "rank"},
    "ordcal_noint": {"use_pairs": False},
}


def run_ablation(
    root: Path,
    data: Dataset,
    variant: str,
    seed: int,
    protocol: dict[str, Any],
    out_dir: Path,
) -> pd.DataFrame:
    """Write predictions and selection records for one variant and seed."""
    if variant not in OVERRIDES:
        raise KeyError(f"Unknown ablation '{variant}'")
    base = load_yaml(root / "configs" / "models" / "ordcal.yaml")["params"]
    folds = make_folds(data.y, data.signatures, protocol["n_splits"], seed)
    frames = []
    for fold, (fit_idx, test_idx) in enumerate(folds):
        chosen = read_json(
            out_dir / "selection" / f"ordcal_s{seed}_f{fold}.json"
        )
        params = {**base, **chosen["params"], **OVERRIDES[variant]}
        X_fit = data.X.iloc[fit_idx].reset_index(drop=True)
        y_fit = data.y[fit_idx]
        tr, va = inner_split(y_fit, data.signatures[fit_idx], protocol, seed)
        X_va, y_va = X_fit.iloc[va], y_fit[va]
        model = build_model("ordcal", seed, **params).fit(
            X_fit.iloc[tr], y_fit[tr], X_va, y_va
        )
        p_va = model.predict_proba(X_va)
        fit = FoldFit(
            model_name=variant,
            params=params,
            model=model,
            calibrators={"raw": StateCalibrator("raw")},
            state="raw",
            thresholds={},
            validation={
                "auroc": auroc(y_va, p_va),
                "logloss": logloss(y_va, p_va),
                "best_iteration": model.best_iteration,
            },
        )
        write_json(
            selection_record(fit, seed, fold, "ablation"),
            out_dir / "selection" / f"{variant}_s{seed}_f{fold}.json",
        )
        frames.append(
            predict_test(
                fit,
                data.X.iloc[test_idx],
                data.y[test_idx],
                data.df["id_row"].to_numpy()[test_idx],
                data.labels.iloc[test_idx],
                seed,
                fold,
            )
        )
    predictions = pd.concat(frames, ignore_index=True)
    write_table(
        predictions, out_dir / "predictions" / f"{variant}_s{seed}.parquet"
    )
    return predictions
