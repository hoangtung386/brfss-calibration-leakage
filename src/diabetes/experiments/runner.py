"""Run the (model, seed, fold) grid and write artifacts under ``results/``.

Layout:
    results/splits/            fold indices (make_splits)
    results/selection/         chosen config per fold, written before test
    results/tuning/            every candidate's validation metrics
    results/predictions/       test predictions, all states, per model and seed
    results/metrics/           per-fold test metrics
    results/manifest.json      dataset hash, environment, protocol hash
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from diabetes.data.dedup import dedup_exact, signature_groups
from diabetes.data.groups import subgroup_labels
from diabetes.data.load import FEATURES, TARGET, load_original
from diabetes.data.splits import make_folds
from diabetes.experiments.evaluate import predict_test
from diabetes.experiments.fold import FoldFit, fit_fold, fit_frozen
from diabetes.io import (
    build_manifest,
    code_hash,
    config_hash,
    load_yaml,
    read_json,
    sha256_file,
    write_json,
    write_table,
)
from diabetes.metrics.calibration import brier, observed_expected
from diabetes.metrics.discrimination import auroc
from diabetes.metrics.operating import operating_point


@dataclass
class Dataset:
    """Deduplicated rows: features, labels, signature groups and subgroups."""

    df: pd.DataFrame
    X: pd.DataFrame
    y: np.ndarray
    signatures: np.ndarray
    labels: pd.DataFrame


def load_dataset(root: Path, protocol: dict[str, Any]) -> Dataset:
    """Load, deduplicate and check the counts fixed by protocol sec. 2."""
    raw = load_original(root / "dataset" / "original.csv")
    df = dedup_exact(raw)
    expected = protocol["expected"]
    positives = int(df[TARGET].sum())
    if (
        len(df) != expected["rows_after_dedup"]
        or positives != expected["positives_after_dedup"]
    ):
        raise ValueError(
            f"Dedup gives {len(df)} rows and {positives} positives; "
            f"protocol expects {expected}"
        )
    return Dataset(
        df=df,
        X=df[FEATURES].reset_index(drop=True),
        y=df[TARGET].to_numpy(),
        signatures=signature_groups(df),
        labels=subgroup_labels(df).reset_index(drop=True),
    )


def selection_record(
    fit: FoldFit, seed: int, fold: int, run_id: str
) -> dict[str, Any]:
    """What was chosen on validation, written before the test fold is read."""
    return {
        "model": fit.model_name,
        "seed": seed,
        "fold": fold,
        "run_id": run_id,
        "state": fit.state,
        "params": fit.params,
        "validation": fit.validation,
        "thresholds": fit.thresholds,
    }


def fold_metrics(
    preds: pd.DataFrame,
    thresholds: dict[float, float],
    run_id: str,
    model: str,
    seed: int,
    fold: int,
) -> dict[str, Any]:
    """Test metrics allowed per fold (protocol sec. 7.3): AUROC, Brier, O/E,
    and the fixed-threshold operating points chosen on validation."""
    y, p = preds["y"].to_numpy(), preds["p"].to_numpy()
    row: dict[str, Any] = {
        "run_id": run_id,
        "model": model,
        "seed": seed,
        "fold": fold,
        "auroc": auroc(y, p),
        "brier": brier(y, p),
        "o_e": observed_expected(y, p),
    }
    for target, threshold in thresholds.items():
        prefix = f"sens{round(target * 100)}"
        row[f"{prefix}_threshold"] = threshold
        row.update(
            {
                f"{prefix}_{k}": v
                for k, v in operating_point(y, p, threshold).items()
            }
        )
    return row


def verify_frozen(
    root: Path, record: dict[str, Any], stem: str
) -> None:
    """Abort before any test row if the freeze no longer matches the tree."""
    if record.get("test_rows_read") is not False:
        raise RuntimeError(
            f"{stem}: freeze record does not certify test_rows_read=False"
        )
    if record.get("code_sha256") != code_hash(root):
        raise RuntimeError(
            f"{stem}: source changed since the freeze; re-run "
            "scripts/freeze_selection.py before the official run"
        )
    protocol_now = sha256_file(Path(root) / "configs" / "protocol.yaml")
    if record.get("protocol_sha256") != protocol_now:
        raise RuntimeError(
            f"{stem}: configs/protocol.yaml changed since the freeze; "
            "re-run scripts/freeze_selection.py"
        )


def used_record(
    fit: FoldFit,
    record: dict[str, Any],
    seed: int,
    fold: int,
    run_id: str,
    root: Path,
) -> dict[str, Any]:
    """What the official run actually used, kept beside the frozen record."""
    return {
        "model": fit.model_name,
        "seed": seed,
        "fold": fold,
        "run_id": run_id,
        "mode": "frozen_refit",
        "params": fit.params,
        "state": fit.state,
        "thresholds": fit.thresholds,
        "validation": fit.validation,
        "frozen_code_sha256": record.get("code_sha256"),
        "frozen_protocol_sha256": record.get("protocol_sha256"),
        "frozen_source": record.get("source"),
        "used_code_sha256": code_hash(root),
        "test_rows_read": False,
    }


def run_model(
    root: Path,
    data: Dataset,
    name: str,
    seed: int,
    protocol: dict[str, Any],
    out_dir: Path,
    frozen: bool = False,
) -> pd.DataFrame:
    """All folds of one model for one seed. Returns the fold metrics."""
    spec = load_yaml(root / "configs" / "models" / f"{name}.yaml")
    base = spec.get("params", {})
    run_id = config_hash(
        {"protocol": protocol, "model": spec, "name": name}, seed
    )
    folds = make_folds(data.y, data.signatures, protocol["n_splits"], seed)
    frames, metrics = [], []
    for fold, (fit_idx, test_idx) in enumerate(folds):
        stem = f"{name}_s{seed}_f{fold}"
        fit_args = (
            data.X.iloc[fit_idx],
            data.y[fit_idx],
            data.signatures[fit_idx],
            data.labels.iloc[fit_idx].reset_index(drop=True),
            name,
            spec,
        )
        if frozen:
            record = read_json(out_dir / "selection" / f"{stem}.json")
            verify_frozen(root, record, stem)
            fit = fit_frozen(*fit_args, protocol, seed, record=record)
            write_json(
                used_record(fit, record, seed, fold, run_id, root),
                out_dir / "selection_used" / f"{stem}.json",
            )
        else:
            fit = fit_fold(*fit_args, base, protocol, seed)
            write_json(
                selection_record(fit, seed, fold, run_id),
                out_dir / "selection" / f"{stem}.json",
            )
            write_table(fit.search, out_dir / "tuning" / f"{stem}.csv")
        preds = predict_test(
            fit,
            data.X.iloc[test_idx],
            data.y[test_idx],
            data.df["id_row"].to_numpy()[test_idx],
            data.labels.iloc[test_idx],
            seed,
            fold,
        )
        preds["run_id"] = run_id
        frames.append(preds)
        selected = preds[preds["selected"]]
        metrics.append(
            fold_metrics(selected, fit.thresholds, run_id, name, seed, fold)
        )
    predictions = pd.concat(frames, ignore_index=True)
    metrics_df = pd.DataFrame(metrics)
    write_table(
        predictions, out_dir / "predictions" / f"{name}_s{seed}.parquet"
    )
    write_table(metrics_df, out_dir / "metrics" / f"{name}_s{seed}.csv")
    return metrics_df


def run_grid(
    root: Path,
    models: Sequence[str] | None = None,
    seeds: Sequence[int] | None = None,
    out_dir: Path | None = None,
    frozen: bool | None = None,
) -> pd.DataFrame:
    """Run every requested (model, seed) pair. Returns all fold metrics."""
    root = Path(root)
    out_dir = out_dir or root / "results"
    protocol = load_yaml(root / "configs" / "protocol.yaml")
    if frozen is None:
        frozen = (
            protocol.get("official_run", {}).get("mode") == "frozen_refit"
        )
    data = load_dataset(root, protocol)
    write_json(
        {
            **build_manifest(root / "dataset" / "original.csv"),
            "protocol_hash": config_hash({"protocol": protocol}, 0),
            "code_sha256": code_hash(root),
            "run_mode": "frozen_refit" if frozen else "tune",
        },
        out_dir / "manifest.json",
    )
    names = list(models or protocol["models"])
    seeds = list(seeds or protocol["seeds"])
    results = [
        run_model(root, data, name, seed, protocol, out_dir, frozen=frozen)
        for name in names
        for seed in seeds
    ]
    return pd.concat(results, ignore_index=True)
