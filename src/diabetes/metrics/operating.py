"""Operating thresholds and operating-point metrics.

Thresholds are chosen on validation rows and then applied to test rows.
"""

from __future__ import annotations

import numpy as np


def threshold_for_sensitivity(
    y: np.ndarray, p: np.ndarray, target: float
) -> float:
    """Largest threshold whose sensitivity on (y, p) is at least ``target``.

    A case is predicted positive when ``p >= threshold``.
    """
    y = np.asarray(y)
    p = np.asarray(p)
    pos_scores = np.sort(p[y == 1])
    if len(pos_scores) == 0:
        raise ValueError("No positive cases to choose a threshold from")
    allowed_misses = int(np.floor((1 - target) * len(pos_scores) + 1e-12))
    return float(pos_scores[allowed_misses])


def _safe_div(num: float, den: float) -> float:
    return float(num / den) if den else float("nan")


def operating_point(
    y: np.ndarray, p: np.ndarray, threshold: float
) -> dict[str, float]:
    """Sensitivity, specificity, PPV, NPV and error counts."""
    y = np.asarray(y)
    flagged = np.asarray(p) >= threshold
    tp = int(np.sum(flagged & (y == 1)))
    fp = int(np.sum(flagged & (y == 0)))
    fn = int(np.sum(~flagged & (y == 1)))
    tn = int(np.sum(~flagged & (y == 0)))
    return {
        "sensitivity": _safe_div(tp, tp + fn),
        "specificity": _safe_div(tn, tn + fp),
        "ppv": _safe_div(tp, tp + fp),
        "npv": _safe_div(tn, tn + fn),
        "fn": fn,
        "fp": fp,
    }
