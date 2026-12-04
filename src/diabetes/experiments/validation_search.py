"""Validation-only search for overnight runs (protocol sec. 5 and 11).

For each model, ``fit_fold`` runs the full tuning and calibration on the fit
set of one outer fold. The test rows of that fold are never indexed here, so
no test metric is produced. Outputs go to ``results/validation_only/`` and
never to ``results/selection/``, so they cannot be mistaken for an official
run.
"""

from __future__ import annotations

import traceback
from pathlib import Path
from typing import Any

from diabetes.data.splits import make_folds
from diabetes.experiments.fold import fit_fold
from diabetes.experiments.profiling import peak_gpu_memory_mb, timer
from diabetes.experiments.runner import Dataset
from diabetes.io import load_yaml, write_json, write_table


def run_validation_search(
    root: Path,
    data: Dataset,
    models: list[str],
    seed: int,
    fold: int,
    protocol: dict[str, Any],
    out_dir: Path,
) -> dict[str, Any]:
    """Tune every model on the validation part of one fold. Returns a summary.

    A model that fails is logged with its traceback and the run continues.
    """
    fit_idx, _ = make_folds(
        data.y, data.signatures, protocol["n_splits"], seed
    )[fold]
    summary: dict[str, Any] = {"seed": seed, "fold": fold, "models": {}}
    for name in models:
        spec = load_yaml(root / "configs" / "models" / f"{name}.yaml")
        base = spec.get("params", {})
        try:
            with timer() as clock:
                result = fit_fold(
                    data.X.iloc[fit_idx],
                    data.y[fit_idx],
                    data.signatures[fit_idx],
                    data.labels.iloc[fit_idx].reset_index(drop=True),
                    name,
                    spec,
                    base,
                    protocol,
                    seed,
                )
            stem = f"{name}_s{seed}_f{fold}"
            write_table(result.search, out_dir / f"{stem}_search.csv")
            entry: dict[str, Any] = {
                "status": "ok",
                "fit_seconds_total": clock["seconds"],
                "state": result.state,
                "validation": result.validation,
                "params": result.params,
                "peak_gpu_mb": peak_gpu_memory_mb(),
            }
            if name == "ordcal":
                entry["history"] = result.model.history_
                entry["parameters"] = result.model.parameter_count()
            write_json(entry, out_dir / f"{stem}.json")
        except Exception:
            entry = {"status": "failed", "traceback": traceback.format_exc()}
        summary["models"][name] = {
            k: v for k, v in entry.items() if k not in {"history", "traceback"}
        }
        write_json(summary, out_dir / f"summary_s{seed}_f{fold}.json")
    return summary
