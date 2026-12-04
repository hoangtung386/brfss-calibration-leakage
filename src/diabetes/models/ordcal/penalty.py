"""Cell-wise smooth ECE penalty for the ORDCAL loss (protocol sec. 4.1c).

For each cell c and kernel bin b with centre t_b:

    r_cb = sum_i k_b(p_i) * (y_i - p_i)
    v_cb = sum_i k_b(p_i)**2 * p_i * (1 - p_i)
    n_cb = sum_i k_b(p_i)
    penalty = (sum_cb (r_cb**2 - v_cb) / (n_cb + eps)) / N

v_cb is the variance of r_cb when y_i ~ Bernoulli(p_i). Subtracting it makes
r_cb**2 - v_cb unbiased for the squared bias of r_cb, so the penalty has mean
zero when p is calibrated (protocol v1.2, sec. 4.1c). Without it the penalty
had a positive floor of about 0.004 per batch at batch 4096, the same size
as the value it was meant to measure (v1.1 diagnosis, results/diagnosis).

N is the number of rows in the batch (protocol v1.1, sec. 4.1c). Dividing by
N keeps the penalty on the scale of a per-row loss, so lam is comparable to
the BCE term whatever the batch size.

k_b is a triangular kernel with width 1 / (N_BINS - 1). Only cells with at
least ``min_cell_rows`` rows in the batch count.
"""

from __future__ import annotations

import torch

N_BINS = 10
EPS = 1.0
MIN_CELL_ROWS = 50


def triangular_kernel(p: torch.Tensor, n_bins: int = N_BINS) -> torch.Tensor:
    """Weights of each probability in each of ``n_bins`` triangular bins."""
    centres = torch.linspace(0.0, 1.0, n_bins, dtype=p.dtype, device=p.device)
    width = 1.0 / (n_bins - 1)
    distance = (p[:, None] - centres[None, :]).abs() / width
    return torch.clamp(1.0 - distance, min=0.0)


def smooth_ece_penalty(
    p: torch.Tensor,
    y: torch.Tensor,
    cell: torch.Tensor,
    n_cells: int,
    n_bins: int = N_BINS,
    eps: float = EPS,
    min_cell_rows: int = MIN_CELL_ROWS,
) -> torch.Tensor:
    """Differentiable cell-wise smooth ECE of one batch, per row (a scalar).

    Bias-corrected: the variance of each residual sum is removed (v1.2).
    """
    n_rows = p.numel()
    kernel = triangular_kernel(p, n_bins)
    resid = kernel * (y - p)[:, None]
    var = kernel**2 * (p * (1.0 - p))[:, None]
    zeros = torch.zeros(n_cells, n_bins, dtype=p.dtype, device=p.device)
    num = zeros.index_add(0, cell, resid)
    den = zeros.index_add(0, cell, kernel)
    var_sum = zeros.index_add(0, cell, var)
    counts = torch.bincount(cell, minlength=n_cells)
    valid = counts >= min_cell_rows
    gain = (num[valid] ** 2 - var_sum[valid]) / (den[valid] + eps)
    return gain.sum() / n_rows


def cell_counts(cell: torch.Tensor, n_cells: int) -> torch.Tensor:
    """Rows per cell in a batch; used to report the penalty's noise."""
    return torch.bincount(cell, minlength=n_cells)
