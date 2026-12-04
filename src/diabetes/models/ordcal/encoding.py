"""Input encodings for ORDCAL, fitted on the training rows only.

Ordinal features use a thermometer code: a variable with K levels becomes
K-1 bits, and bit j (j = 0..K-2) is 1 when the value is at least j + 2.
GenHlth = 3 with K = 5 gives (1, 1, 0, 0). The ``rank`` encoding replaces the
thermometer with one z-scored column (ablation noOrd).
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from diabetes.data.load import FEATURES

ORDINAL_LEVELS = {"GenHlth": 5, "Age": 13, "Education": 6, "Income": 8}
NUMERIC = ("BMI", "MentHlth", "PhysHlth")
PAIRS = (
    ("Age", "GenHlth"),
    ("Age", "Income"),
    ("Education", "Income"),
    ("BMI", "Age"),
)
ENCODINGS = ("thermometer", "rank")


def thermometer(values: np.ndarray, levels: int) -> np.ndarray:
    """Thermometer code of integer values in ``1..levels``."""
    x = np.asarray(values, dtype=int)
    if x.size and (x.min() < 1 or x.max() > levels):
        raise ValueError(f"values must lie in 1..{levels}")
    cuts = np.arange(2, levels + 1)
    return (x[:, None] >= cuts[None, :]).astype(np.float32)


class FeatureEncoder:
    """Turn a frame of the 21 features into one block per feature."""

    def __init__(self, encoding: str = "thermometer") -> None:
        if encoding not in ENCODINGS:
            raise ValueError(f"encoding must be one of {ENCODINGS}")
        self.encoding = encoding

    def fit(self, X: pd.DataFrame) -> FeatureEncoder:
        """Store z-score statistics for numeric features (and for ranks)."""
        scaled = list(NUMERIC)
        if self.encoding == "rank":
            scaled += list(ORDINAL_LEVELS)
        self.mean_ = {c: float(X[c].mean()) for c in scaled}
        self.std_ = {c: max(float(X[c].std()), 1e-12) for c in scaled}
        return self

    def block_sizes(self) -> dict[str, int]:
        """Number of columns each feature contributes."""
        sizes = {}
        for name in FEATURES:
            if name in ORDINAL_LEVELS and self.encoding == "thermometer":
                sizes[name] = ORDINAL_LEVELS[name] - 1
            else:
                sizes[name] = 1
        return sizes

    def transform(self, X: pd.DataFrame) -> dict[str, np.ndarray]:
        """Return ``{feature: array of shape (n, block_size)}``."""
        blocks = {}
        for name in FEATURES:
            values = X[name].to_numpy()
            if name in ORDINAL_LEVELS and self.encoding == "thermometer":
                blocks[name] = thermometer(values, ORDINAL_LEVELS[name])
            elif name in self.mean_:
                z = (values - self.mean_[name]) / self.std_[name]
                blocks[name] = z.reshape(-1, 1).astype(np.float32)
            else:
                blocks[name] = values.reshape(-1, 1).astype(np.float32)
        return blocks
