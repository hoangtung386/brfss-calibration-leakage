"""Discrimination metrics. Undefined (NaN) when only one class is present."""

from __future__ import annotations

import numpy as np
from sklearn.metrics import average_precision_score, roc_auc_score


def has_both_classes(y: np.ndarray) -> bool:
    """True when ``y`` contains at least one positive and one negative."""
    y = np.asarray(y)
    return y.min() != y.max()


def auroc(y: np.ndarray, p: np.ndarray) -> float:
    """Area under the ROC curve; NaN when one class is missing."""
    if not has_both_classes(y):
        return float("nan")
    return float(roc_auc_score(y, p))


def auprc(y: np.ndarray, p: np.ndarray) -> float:
    """Average precision; NaN when one class is missing."""
    if not has_both_classes(y):
        return float("nan")
    return float(average_precision_score(y, p))
