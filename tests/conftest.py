"""Shared fixtures. Synthetic data keeps the real feature names and ranges."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from diabetes.data.dedup import signature_groups
from diabetes.data.groups import subgroup_labels
from diabetes.data.load import FEATURES, load_original
from diabetes.io import load_yaml

ROOT = Path(__file__).resolve().parents[1]


def make_synthetic(n: int, seed: int = 0) -> pd.DataFrame:
    """Features with the real names and ranges, and a binary ``y``."""
    rng = np.random.default_rng(seed)
    X = pd.DataFrame(index=range(n))
    for name in FEATURES:
        X[name] = rng.integers(0, 2, n)
    X["GenHlth"] = rng.integers(1, 6, n)
    X["Age"] = rng.integers(1, 14, n)
    X["Education"] = rng.integers(1, 7, n)
    X["Income"] = rng.integers(1, 9, n)
    X["Sex"] = rng.integers(0, 2, n)
    X["BMI"] = rng.normal(28, 6, n)
    X["MentHlth"] = rng.integers(0, 31, n).astype(float)
    X["PhysHlth"] = rng.integers(0, 31, n).astype(float)
    logit = 0.5 * X["GenHlth"] + 0.3 * X["Age"] - 0.4 * X["Income"] - 2.5
    X["y"] = (rng.random(n) < 1 / (1 + np.exp(-logit))).astype(int)
    return X


@pytest.fixture(scope="session")
def raw_df() -> pd.DataFrame:
    df = load_original(ROOT / "dataset" / "original.csv")
    return df


@pytest.fixture(scope="session")
def synth() -> dict:
    """Synthetic features, labels, signature groups and subgroup labels."""
    df = make_synthetic(4000, seed=0)
    y = df.pop("y").to_numpy()
    return {
        "X": df,
        "y": y,
        "groups": signature_groups(df),
        "labels": subgroup_labels(df).reset_index(drop=True),
    }


@pytest.fixture(scope="session")
def protocol() -> dict:
    """The real protocol with a small tuning budget, for fast tests."""
    proto = load_yaml(ROOT / "configs" / "protocol.yaml")
    proto["tuning"] = {**proto["tuning"], "n_iter": 2}
    return proto


@pytest.fixture(scope="session")
def model_spec():
    def _load(name: str) -> dict:
        return load_yaml(ROOT / "configs" / "models" / f"{name}.yaml")

    return _load
