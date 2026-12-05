"""Replot the decision curve of paper Figure 3 with a narrower y axis.

Same data and same computation as ``decision_curve_figure`` in
``src/diabetes/reporting/figures.py``: the selected calibration state of
each model, read from ``results/predictions/*.parquet``, scored with
``diabetes.metrics.decision.decision_curve`` over thresholds 1% to 50%.
Only the axis limits and the figure height differ. ``src/`` is not changed.

The y axis is clipped at ``Y_MIN``. The treat-all curve falls below it and
leaves the plot. The script stops if any model curve is outside the axis,
so no model value is hidden by the clip.

Writes results/figures/decision_curve.png and copies it to
paper/tex/figures/decision_curve.png.
"""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from diabetes.metrics.decision import decision_curve  # noqa: E402
from diabetes.reporting.figures import read_results  # noqa: E402

Y_MIN, Y_MAX = -0.05, 0.15
FIG_SIZE = (6, 3.4)
THRESHOLDS = np.linspace(0.01, 0.5, 50)
RESULTS_PNG = ROOT / "results" / "figures" / "decision_curve.png"
PAPER_PNG = ROOT / "paper" / "tex" / "figures" / "decision_curve.png"


def main() -> None:
    predictions = read_results(ROOT / "results" / "predictions", "*.parquet")
    selected = predictions[predictions["selected"]]
    fig, ax = plt.subplots(figsize=FIG_SIZE)
    lo, hi = [], []
    treat_all = None
    for model, part in selected.groupby("model"):
        curve = decision_curve(
            part["y"].to_numpy(), part["p"].to_numpy(), THRESHOLDS
        )
        ax.plot(curve["threshold"], curve["model"], label=model)
        lo.append(float(curve["model"].min()))
        hi.append(float(curve["model"].max()))
        treat_all = curve["treat_all"]
    if treat_all is not None:
        ax.plot(THRESHOLDS, treat_all, "k:", label="treat all")
    ax.axhline(0, color="gray", linewidth=1, label="treat none")
    ax.set_ylim(Y_MIN, Y_MAX)
    ax.set_xlabel("Threshold")
    ax.set_ylabel("Net benefit")
    ax.legend()
    if min(lo) < Y_MIN or max(hi) > Y_MAX:
        raise SystemExit(
            f"model curves outside the axis: min {min(lo):.4f}, "
            f"max {max(hi):.4f}; axis is [{Y_MIN}, {Y_MAX}]"
        )
    fig.tight_layout()
    RESULTS_PNG.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(RESULTS_PNG, dpi=300)
    plt.close(fig)
    PAPER_PNG.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(RESULTS_PNG, PAPER_PNG)
    print(f"models min {min(lo):.4f} max {max(hi):.4f}; "
          f"axis [{Y_MIN}, {Y_MAX}]; wrote {RESULTS_PNG} and {PAPER_PNG}")


if __name__ == "__main__":
    main()
