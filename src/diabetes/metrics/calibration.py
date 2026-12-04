"""Calibration metrics (protocol sec. 7.1)."""

from __future__ import annotations

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import brier_score_loss, log_loss

EPS = 1e-6


def clip_prob(p: np.ndarray) -> np.ndarray:
    """Keep probabilities away from 0 and 1 before taking logits."""
    return np.clip(np.asarray(p, dtype=float), EPS, 1 - EPS)


def logit(p: np.ndarray) -> np.ndarray:
    """Clipped logit."""
    p = clip_prob(p)
    return np.log(p / (1 - p))


def brier(y: np.ndarray, p: np.ndarray) -> float:
    """Brier score."""
    return float(brier_score_loss(y, p))


def logloss(y: np.ndarray, p: np.ndarray) -> float:
    """Binary cross-entropy of clipped probabilities."""
    return float(log_loss(y, clip_prob(p), labels=[0, 1]))


def ece(y: np.ndarray, p: np.ndarray, n_bins: int = 10) -> float:
    """Expected calibration error with equal-width bins.

    Equals sum_b (n_b / n) * |mean(y in b) - mean(p in b)|, computed with
    bin sums so that large inputs stay fast.
    """
    y = np.asarray(y, dtype=float)
    p = np.asarray(p, dtype=float)
    bins = np.clip(np.floor(p * n_bins).astype(int), 0, n_bins - 1)
    sum_y = np.bincount(bins, weights=y, minlength=n_bins)
    sum_p = np.bincount(bins, weights=p, minlength=n_bins)
    return float(np.abs(sum_y - sum_p).sum() / len(p))


def slope_intercept(y: np.ndarray, p: np.ndarray) -> tuple[float, float]:
    """Calibration slope and intercept from logit(y) ~ a + b * logit(p).

    A near-unpenalised logistic fit (C is large). Both values are 1 and 0
    for a perfectly calibrated model.
    """
    z = logit(p).reshape(-1, 1)
    model = LogisticRegression(C=1e9, max_iter=5000).fit(z, y)
    return float(model.coef_[0, 0]), float(model.intercept_[0])


def observed_expected(y: np.ndarray, p: np.ndarray) -> float:
    """Observed events divided by expected events."""
    return float(np.sum(y) / np.sum(p))
