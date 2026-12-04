"""Map model names used in configs to classes, and seed them per run."""

from __future__ import annotations

from diabetes.models.base import BaseModel
from diabetes.models.gbdt import CatBoostModel, LightGBMModel, XGBoostModel
from diabetes.models.linear import LogisticModel
from diabetes.models.ordcal import ORDCAL

MODELS: dict[str, type[BaseModel]] = {
    "logreg": LogisticModel,
    "lightgbm": LightGBMModel,
    "xgboost": XGBoostModel,
    "catboost": CatBoostModel,
    "ordcal": ORDCAL,
}

# Keyword each library uses for its random seed. Logistic regression is
# deterministic and has none.
SEED_KEYS: dict[str, str | None] = {
    "logreg": None,
    "lightgbm": "random_state",
    "xgboost": "random_state",
    "catboost": "random_seed",
    "ordcal": "seed",
}


def build_model(name: str, seed: int = 0, **params) -> BaseModel:
    """Instantiate a model by its config name, seeded with the run seed."""
    if name not in MODELS:
        raise KeyError(f"Unknown model '{name}'. Known: {sorted(MODELS)}")
    key = SEED_KEYS[name]
    if key is not None:
        params = {key: seed, **params}
    return MODELS[name](**params)
