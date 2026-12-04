"""Decision-curve analysis."""

from __future__ import annotations

import numpy as np
import pandas as pd


def net_benefit(y: np.ndarray, p: np.ndarray, threshold: float) -> float:
    """Net benefit at a probability threshold in (0, 1)."""
    if not 0 < threshold < 1:
        raise ValueError("threshold must be in (0, 1)")
    y = np.asarray(y)
    flagged = np.asarray(p) >= threshold
    n = len(y)
    tp = np.sum(flagged & (y == 1))
    fp = np.sum(flagged & (y == 0))
    return float(tp / n - fp / n * threshold / (1 - threshold))


def treat_all_net_benefit(y: np.ndarray, threshold: float) -> float:
    """Net benefit of flagging everyone."""
    prevalence = float(np.mean(y))
    return prevalence - (1 - prevalence) * threshold / (1 - threshold)


def decision_curve(
    y: np.ndarray, p: np.ndarray, thresholds: np.ndarray
) -> pd.DataFrame:
    """Net benefit of the model, treat-all and treat-none over thresholds."""
    return pd.DataFrame(
        {
            "threshold": thresholds,
            "model": [net_benefit(y, p, t) for t in thresholds],
            "treat_all": [treat_all_net_benefit(y, t) for t in thresholds],
            "treat_none": 0.0,
        }
    )
