"""Outer folds and the inner validation split, both grouped by signature."""

from __future__ import annotations

import numpy as np
from sklearn.model_selection import StratifiedGroupKFold


def make_folds(
    y: np.ndarray, groups: np.ndarray, n_splits: int, seed: int
) -> list[tuple[np.ndarray, np.ndarray]]:
    """Return ``(fit_idx, test_idx)`` per outer fold.

    Rows that share a signature group never fall on both sides of a fold.
    """
    splitter = StratifiedGroupKFold(
        n_splits=n_splits, shuffle=True, random_state=seed
    )
    return list(splitter.split(np.zeros(len(y)), y, groups))


def split_inner(
    fit_idx: np.ndarray,
    y: np.ndarray,
    groups: np.ndarray,
    fraction: float,
    seed: int,
) -> tuple[np.ndarray, np.ndarray]:
    """Split a fit set into train and validation, grouped and stratified.

    ``y`` and ``groups`` are indexed by ``fit_idx``. The validation part is
    one of ``1 / fraction`` folds, so ``1 / fraction`` must be an integer.
    Both outputs are sorted subsets of ``fit_idx``.
    """
    n_splits = round(1 / fraction)
    if not np.isclose(1 / n_splits, fraction):
        raise ValueError(f"1 / fraction must be an integer, got {fraction}")
    splitter = StratifiedGroupKFold(
        n_splits=n_splits, shuffle=True, random_state=seed
    )
    train_pos, val_pos = next(
        splitter.split(np.zeros(len(fit_idx)), y[fit_idx], groups[fit_idx])
    )
    return np.sort(fit_idx[train_pos]), np.sort(fit_idx[val_pos])
