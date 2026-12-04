"""Figures built only from files in ``results/``."""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from diabetes.io import read_results  # noqa: E402
from diabetes.metrics.decision import decision_curve  # noqa: E402


def reliability_figure(
    predictions: pd.DataFrame, path: Path, n_bins: int = 10
) -> Path:
    """Reliability curves of the selected states, pooled over seeds."""
    fig, ax = plt.subplots(figsize=(5, 5))
    ax.plot([0, 1], [0, 1], "k--", linewidth=1)
    for model, part in predictions[predictions["selected"]].groupby("model"):
        bins = np.clip((part["p"] * n_bins).astype(int), 0, n_bins - 1)
        agg = part.groupby(bins).agg(p=("p", "mean"), y=("y", "mean"))
        ax.plot(agg["p"], agg["y"], marker="o", label=model)
    ax.set_xlabel("Predicted probability")
    ax.set_ylabel("Observed rate")
    ax.legend()
    return _save(fig, path)


def decision_curve_figure(predictions: pd.DataFrame, path: Path) -> Path:
    """Net benefit over thresholds 1% to 50%, selected states."""
    thresholds = np.linspace(0.01, 0.5, 50)
    fig, ax = plt.subplots(figsize=(6, 4))
    selected = predictions[predictions["selected"]]
    treat_all = None
    for model, part in selected.groupby("model"):
        curve = decision_curve(
            part["y"].to_numpy(), part["p"].to_numpy(), thresholds
        )
        ax.plot(curve["threshold"], curve["model"], label=model)
        treat_all = curve["treat_all"]
    if treat_all is not None:
        ax.plot(thresholds, treat_all, "k:", label="treat all")
    ax.axhline(0, color="gray", linewidth=1, label="treat none")
    ax.set_xlabel("Threshold")
    ax.set_ylabel("Net benefit")
    ax.legend()
    return _save(fig, path)


def _save(fig, path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


def build_figures(results_dir: str | Path) -> list[Path]:
    """Write all figures under ``results/figures``."""
    results_dir = Path(results_dir)
    predictions = read_results(results_dir / "predictions", "*.parquet")
    figures = results_dir / "figures"
    return [
        reliability_figure(predictions, figures / "reliability.png"),
        decision_curve_figure(predictions, figures / "decision_curve.png"),
    ]
