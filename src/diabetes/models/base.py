"""Common model interface.

Every model is fit on training rows and, when it needs early stopping, on a
validation set. Test rows never reach ``fit``.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

import numpy as np
import pandas as pd

MAX_ROUNDS = 2000
EARLY_STOPPING_ROUNDS = 50


class BaseModel(ABC):
    """Fit on features and labels, return P(y=1)."""

    best_iteration: int | None = None

    def __init__(self, **params: Any) -> None:
        self.params = params

    @abstractmethod
    def fit(
        self,
        X: pd.DataFrame,
        y: np.ndarray,
        X_val: pd.DataFrame | None = None,
        y_val: np.ndarray | None = None,
    ) -> BaseModel:
        """Fit on the training rows; use ``X_val`` to stop early if needed."""

    @abstractmethod
    def predict_proba(self, X: pd.DataFrame) -> np.ndarray:
        """Return P(y=1) as a 1-D array."""


def require_validation(X_val: object, y_val: object, name: str) -> None:
    """Raise when a model that stops early gets no validation rows."""
    if X_val is None or y_val is None:
        raise ValueError(f"{name} needs a validation set for early stopping")
