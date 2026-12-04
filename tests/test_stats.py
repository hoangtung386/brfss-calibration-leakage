"""Bootstrap intervals (protocol sec. 7.4)."""

import numpy as np

from diabetes.metrics.discrimination import auroc
from diabetes.stats.bootstrap import bootstrap_ci


def test_bootstrap_ci_contains_estimate():
    rng = np.random.default_rng(0)
    y = rng.integers(0, 2, 500)
    p = np.clip(y * 0.3 + rng.random(500) * 0.7, 0, 1)
    est, low, high = bootstrap_ci(
        lambda idx: auroc(y[idx], p[idx]), len(y), n_boot=200, seed=0
    )
    assert low <= est <= high


def test_paired_difference_of_identical_models_is_zero():
    rng = np.random.default_rng(0)
    y = rng.integers(0, 2, 300)
    p = rng.random(300)

    def diff(idx):
        return auroc(y[idx], p[idx]) - auroc(y[idx], p[idx])

    est, low, high = bootstrap_ci(diff, len(y), n_boot=50, seed=0)
    assert est == low == high == 0


def test_same_seed_same_resamples():
    y = np.arange(200) % 2
    p = np.linspace(0, 1, 200)
    a = bootstrap_ci(lambda i: auroc(y[i], p[i]), 200, 100, seed=3)
    b = bootstrap_ci(lambda i: auroc(y[i], p[i]), 200, 100, seed=3)
    assert a == b
