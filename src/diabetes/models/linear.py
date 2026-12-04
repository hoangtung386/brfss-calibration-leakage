"""Logistic regression inside a standardising pipeline."""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from diabetes.models.base import BaseModel


class LogisticModel(BaseModel):
    """StandardScaler followed by LogisticRegression. No early stopping."""

    def fit(
        self,
        X: pd.DataFrame,
        y: np.ndarray,
        X_val: pd.DataFrame | None = None,
        y_val: np.ndarray | None = None,
    ) -> LogisticModel:
        params = {"max_iter": 1000, **self.params}
        self.pipeline_ = make_pipeline(
            StandardScaler(), LogisticRegression(**params)
        )
        self.pipeline_.fit(X, y)
        return self

    def predict_proba(self, X: pd.DataFrame) -> np.ndarray:
        return self.pipeline_.predict_proba(X)[:, 1]
