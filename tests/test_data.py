"""Dedup, grouped splits and cell index (protocol sec. 2, 3, 9)."""

import numpy as np

from diabetes.data.dedup import dedup_exact, signature_groups
from diabetes.data.groups import cell_index, cell_parent, n_cells
from diabetes.data.load import TARGET
from diabetes.data.splits import make_folds, split_inner


def test_dedup_counts(raw_df):
    df = dedup_exact(raw_df)
    assert len(df) == 229474
    assert int(df[TARGET].sum()) == 35097
    assert (df["id_row"] == np.arange(len(df))).all()


def test_group_split(raw_df):
    df = dedup_exact(raw_df)
    y, groups = df[TARGET].to_numpy(), signature_groups(df)
    folds = make_folds(y, groups, 5, seed=0)
    assert len(folds) == 5
    for fit, test in folds:
        assert not set(groups[fit]) & set(groups[test])
        assert not set(fit) & set(test)
    all_test = np.concatenate([t for _, t in folds])
    assert len(np.unique(all_test)) == len(y)


def test_inner_split(synth):
    y, groups = synth["y"], synth["groups"]
    fit_idx = np.arange(3000)
    train, val = split_inner(fit_idx, y, groups, 0.2, seed=0)
    assert set(train) | set(val) == set(fit_idx)
    assert not set(train) & set(val)
    assert abs(len(val) / len(fit_idx) - 0.2) < 0.03
    assert not set(groups[train]) & set(groups[val])


def test_cell_index_range(synth):
    cells = cell_index(synth["X"])
    assert n_cells() == 45
    assert cells.min() >= 0 and cells.max() < 45
    parents = cell_parent(cells)
    assert parents.min() >= 0 and parents.max() < 9
