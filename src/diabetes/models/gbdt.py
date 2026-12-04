"""Gradient-boosted trees with early stopping on validation log-loss."""

from __future__ import annotations

import numpy as np
import pandas as pd

from diabetes.models.base import (
    EARLY_STOPPING_ROUNDS,
    MAX_ROUNDS,
    BaseModel,
    require_validation,
)


class LightGBMModel(BaseModel):
    """LightGBM binary classifier."""

    def fit(
        self,
        X: pd.DataFrame,
        y: np.ndarray,
        X_val: pd.DataFrame | None = None,
        y_val: np.ndarray | None = None,
    ) -> LightGBMModel:
        from lightgbm import LGBMClassifier, early_stopping

        require_validation(X_val, y_val, "LightGBM")
        params = {"n_estimators": MAX_ROUNDS, "verbose": -1, **self.params}
        model = LGBMClassifier(**params)
        # LightGBM 4.7 deprecates eval_set in favour of eval_X / eval_y.
        model.fit(
            X,
            y,
            eval_X=X_val,
            eval_y=y_val,
            callbacks=[early_stopping(EARLY_STOPPING_ROUNDS, verbose=False)],
        )
        self.model_ = model
        self.best_iteration = int(model.best_iteration_ or model.n_estimators_)
        return self

    def predict_proba(self, X: pd.DataFrame) -> np.ndarray:
        return self.model_.predict_proba(X)[:, 1]


class XGBoostModel(BaseModel):
    """XGBoost binary classifier."""

    def fit(
        self,
        X: pd.DataFrame,
        y: np.ndarray,
        X_val: pd.DataFrame | None = None,
        y_val: np.ndarray | None = None,
    ) -> XGBoostModel:
        from xgboost import XGBClassifier

        require_validation(X_val, y_val, "XGBoost")
        params = {
            "n_estimators": MAX_ROUNDS,
            "eval_metric": "logloss",
            "early_stopping_rounds": EARLY_STOPPING_ROUNDS,
            **self.params,
        }
        model = XGBClassifier(**params)
        model.fit(X, y, eval_set=[(X_val, y_val)], verbose=False)
        self.model_ = model
        self.best_iteration = int(model.best_iteration)
        return self

    def predict_proba(self, X: pd.DataFrame) -> np.ndarray:
        return self.model_.predict_proba(X)[:, 1]


class CatBoostModel(BaseModel):
    """CatBoost binary classifier."""

    def fit(
        self,
        X: pd.DataFrame,
        y: np.ndarray,
        X_val: pd.DataFrame | None = None,
        y_val: np.ndarray | None = None,
    ) -> CatBoostModel:
        from catboost import CatBoostClassifier

        require_validation(X_val, y_val, "CatBoost")
        params = {
            "iterations": MAX_ROUNDS,
            "loss_function": "Logloss",
            "early_stopping_rounds": EARLY_STOPPING_ROUNDS,
            "use_best_model": True,
            "allow_writing_files": False,
            "verbose": False,
            **self.params,
        }
        model = CatBoostClassifier(**params)
        model.fit(X, y, eval_set=(X_val, y_val))
        self.model_ = model
        self.best_iteration = int(model.get_best_iteration())
        return self

    def predict_proba(self, X: pd.DataFrame) -> np.ndarray:
        return self.model_.predict_proba(X)[:, 1]
