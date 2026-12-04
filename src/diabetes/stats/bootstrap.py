"""Person-level bootstrap with paired resampling (protocol sec. 7.4).

Each resample is a vector of row indices. A statistic receives the indices
and returns a number, so a difference between two models uses the same rows
for both. The generator is seeded, so every call with the same ``n`` and
``seed`` draws the same resamples.
"""

from __future__ import annotations

from collections.abc import Callable

import numpy as np


def bootstrap_ci(
    statistic: Callable[[np.ndarray], float],
    n: int,
    n_boot: int = 2000,
    alpha: float = 0.05,
    seed: int = 0,
) -> tuple[float, float, float]:
    """Return ``(estimate, low, high)``; NaN resamples are dropped."""
    rng = np.random.default_rng(seed)
    estimate = float(statistic(np.arange(n)))
    values = np.empty(n_boot)
    for b in range(n_boot):
        values[b] = statistic(rng.integers(0, n, n))
    low, high = np.nanquantile(values, [alpha / 2, 1 - alpha / 2])
    return estimate, float(low), float(high)
