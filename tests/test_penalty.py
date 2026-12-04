"""ORDCAL cell-wise penalty (protocol sec. 4.1c, 9)."""

import numpy as np
import torch

from diabetes.models.ordcal.penalty import (
    smooth_ece_penalty,
    triangular_kernel,
)


def _batch(n=4000, seed=0):
    rng = np.random.default_rng(seed)
    p = rng.uniform(0.05, 0.95, n)
    cell = rng.integers(0, 45, n)
    return rng, p, cell


def _penalty(p, y, cell):
    return float(
        smooth_ece_penalty(
            torch.as_tensor(p, dtype=torch.float64),
            torch.as_tensor(y, dtype=torch.float64),
            torch.as_tensor(cell, dtype=torch.long),
            n_cells=45,
        )
    )


def _residual_sums(p, y, cell):
    kernel = triangular_kernel(torch.as_tensor(p, dtype=torch.float64))
    resid = kernel * torch.as_tensor(y - p, dtype=torch.float64)[:, None]
    zeros = torch.zeros(45, 10, dtype=torch.float64)
    return zeros.index_add(0, torch.as_tensor(cell), resid).numpy()


def test_penalty_zero_when_calibrated():
    """With calibrated p, the penalty has mean zero (protocol sec. 9).

    v1.1 failed this: r_cb**2 has the variance of r_cb as a positive floor.
    v1.2 subtracts that variance, so the mean over draws of y ~ Bernoulli(p)
    is within sampling error of zero.
    """
    rng, p, cell = _batch(n=4000)
    values = []
    for _ in range(400):
        y = (rng.random(len(p)) < p).astype(float)
        values.append(_penalty(p, y, cell))
    values = np.asarray(values)
    se = values.std(ddof=1) / np.sqrt(len(values))
    assert abs(values.mean()) / se < 5


def test_shifted_predictions_have_biased_residuals():
    rng, p, cell = _batch(n=4000)
    shifted_p = np.clip(p + 0.2, 0, 1)
    y = (rng.random(len(p)) < p).astype(float)
    resid = _residual_sums(shifted_p, y, cell)
    assert resid.sum() < -100


def test_penalty_increases_with_miscalibration():
    rng, p, cell = _batch()
    y = (rng.random(len(p)) < p).astype(float)
    values = [
        _penalty(np.clip(p + shift, 0, 1), y, cell)
        for shift in (0.0, 0.1, 0.2)
    ]
    assert values[0] < values[1] < values[2]


def test_penalty_ignores_small_cells():
    """A cell with fewer than 50 rows adds nothing to the summed penalty.

    The penalty is divided by the batch size N (v1.1), so the comparison
    rescales both values to the unnormalised sum before comparing.
    """
    rng = np.random.default_rng(1)
    n = 3000
    p = rng.uniform(0.05, 0.95, n)
    cell = rng.integers(0, 44, n)
    y = (rng.random(n) < p).astype(float)
    cell[:10] = 44  # only 10 rows in cell 44
    p_bad, y_bad = p.copy(), y.copy()
    p_bad[:10], y_bad[:10] = 0.99, 0.0  # badly miscalibrated rows
    with_small = _penalty(p_bad, y_bad, cell) * n
    without = _penalty(p[10:], y[10:], cell[10:]) * (n - 10)
    assert abs(with_small - without) < 1e-9


def test_kernel_weights_sum_to_one():
    p = torch.linspace(0, 1, 101, dtype=torch.float64)
    sums = triangular_kernel(p, 10).sum(dim=1)
    assert torch.allclose(sums, torch.ones_like(sums))
