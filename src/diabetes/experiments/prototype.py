"""Prototype (protocol sec. 11): one outer fold, validation rows only.

Measures fit time per model, validation metrics, the penalty's batch noise
and rows per cell in each batch. The test rows of the fold are never indexed.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from diabetes.data.splits import make_folds
from diabetes.experiments.fold import inner_split
from diabetes.experiments.profiling import peak_gpu_memory_mb, timer
from diabetes.experiments.runner import Dataset
from diabetes.io import load_yaml
from diabetes.metrics.calibration import logloss
from diabetes.metrics.discrimination import auroc
from diabetes.models.registry import build_model
from diabetes.tuning import candidate_configs

ORDCAL_PROTOTYPE = {
    "hidden": 16,
    "learning_rate": 1e-3,
    "weight_decay": 1e-5,
    "batch_size": 4096,
    "lam": 1.0,
}


def run_prototype(
    root: Path,
    data: Dataset,
    models: list[str],
    protocol: dict[str, Any],
    seed: int = 0,
    fold: int = 0,
) -> dict[str, Any]:
    """Time one fit per model on the train part of one fold."""
    fit_idx, _ = make_folds(
        data.y, data.signatures, protocol["n_splits"], seed
    )[fold]
    X_fit = data.X.iloc[fit_idx].reset_index(drop=True)
    y_fit = data.y[fit_idx]
    tr, va = inner_split(y_fit, data.signatures[fit_idx], protocol, seed)
    X_tr, y_tr = X_fit.iloc[tr], y_fit[tr]
    X_va, y_va = X_fit.iloc[va], y_fit[va]

    report: dict[str, Any] = {
        "seed": seed,
        "fold": fold,
        "n_train": len(tr),
        "n_validation": len(va),
    }
    for name in models:
        spec = load_yaml(root / "configs" / "models" / f"{name}.yaml")
        if name == "ordcal":
            params = {**spec["params"], **ORDCAL_PROTOTYPE}
        else:
            params = {
                **spec.get("params", {}),
                **candidate_configs(spec, 1, seed)[0],
            }
        model = build_model(name, seed, **params)
        with timer() as clock:
            model.fit(X_tr, y_tr, X_va, y_va)
        p_va = model.predict_proba(X_va)
        entry: dict[str, Any] = {
            "params": params,
            "fit_seconds": clock["seconds"],
            "best_iteration": model.best_iteration,
            "auroc_validation": auroc(y_va, p_va),
            "logloss_validation": logloss(y_va, p_va),
            "peak_gpu_mb": peak_gpu_memory_mb(),
        }
        if name == "ordcal":
            entry["parameters"] = model.parameter_count()
            entry["history"] = model.history_
        report[name] = entry
    return report
