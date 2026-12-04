"""Input encodings for ORDCAL (protocol sec. 4.1a, 9)."""

import numpy as np
import pandas as pd
import pytest

from diabetes.data.load import FEATURES
from diabetes.models.ordcal.encoding import (
    ORDINAL_LEVELS,
    FeatureEncoder,
    thermometer,
)


def test_thermometer_encoding():
    assert thermometer(np.array([3]), 5).tolist() == [[1, 1, 0, 0]]
    assert thermometer(np.array([1]), 5).tolist() == [[0, 0, 0, 0]]
    assert thermometer(np.array([5]), 5).tolist() == [[1, 1, 1, 1]]


def test_thermometer_rejects_out_of_range():
    with pytest.raises(ValueError):
        thermometer(np.array([0]), 5)


def test_block_sizes_and_shapes(synth):
    X = synth["X"]
    for encoding in ("thermometer", "rank"):
        enc = FeatureEncoder(encoding).fit(X)
        blocks = enc.transform(X)
        sizes = enc.block_sizes()
        assert list(blocks) == FEATURES
        for name in FEATURES:
            assert blocks[name].shape == (len(X), sizes[name])
    assert FeatureEncoder("thermometer").fit(X).block_sizes()["Age"] == 12
    assert FeatureEncoder("rank").fit(X).block_sizes()["Age"] == 1


def test_numeric_scaling_uses_training_statistics(synth):
    X = synth["X"]
    train, test = X.iloc[:3000], X.iloc[3000:]
    enc = FeatureEncoder().fit(train)
    z = enc.transform(test)["BMI"].ravel()
    expected = (test["BMI"].to_numpy() - train["BMI"].mean()) / (
        train["BMI"].std()
    )
    assert np.allclose(z, expected, atol=1e-5)


def test_thermometer_level_counts():
    assert ORDINAL_LEVELS == {
        "GenHlth": 5,
        "Age": 13,
        "Education": 6,
        "Income": 8,
    }
    frame = pd.DataFrame({name: [1] for name in FEATURES})
    frame["Age"] = 13
    blocks = FeatureEncoder().fit(frame).transform(frame)
    assert blocks["Age"].sum() == 12
