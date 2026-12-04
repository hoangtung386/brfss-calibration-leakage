"""Candidate generation and the two-step selection rule (protocol sec. 5)."""

import numpy as np
import pandas as pd

from diabetes.tuning import candidate_configs, sample_params, select_candidate


def test_logreg_grid_is_exactly_four_values(model_spec):
    configs = candidate_configs(model_spec("logreg"), n_iter=30, seed=0)
    assert [c["C"] for c in configs] == [0.01, 0.1, 1, 10]


def test_random_search_budget_and_seed(model_spec):
    spec = model_spec("lightgbm")
    a = candidate_configs(spec, n_iter=30, seed=0)
    b = candidate_configs(spec, n_iter=30, seed=0)
    c = candidate_configs(spec, n_iter=30, seed=1)
    assert len(a) == 30 and a == b and a != c


def test_space_bounds_respected(model_spec):
    spec = model_spec("lightgbm")
    for cfg in candidate_configs(spec, n_iter=50, seed=0):
        assert 15 <= cfg["num_leaves"] <= 255
        assert 20 <= cfg["min_child_samples"] <= 200
        assert 0.01 <= cfg["learning_rate"] <= 0.2
        assert 0.5 <= cfg["feature_fraction"] <= 1.0


def test_sample_params_types():
    rng = np.random.default_rng(0)
    space = {
        "a": {"type": "int", "low": 1, "high": 3},
        "b": {"type": "choice", "values": [7]},
        "c": {"type": "uniform", "low": 0, "high": 1},
        "d": {"type": "logint", "low": 15, "high": 255},
    }
    out = sample_params(space, rng)
    assert out["b"] == 7 and 1 <= out["a"] <= 3 and 0 <= out["c"] <= 1
    assert isinstance(out["d"], int) and 15 <= out["d"] <= 255


def _table(auroc, gece, logloss):
    return pd.DataFrame({"auroc": auroc, "gece": gece, "logloss": logloss})


def test_step_one_drops_candidates_below_auroc_tolerance():
    # 0.79 is more than 0.005 below 0.80, so only row 0 survives step 1.
    table = _table([0.80, 0.79], [0.050, 0.001], [0.40, 0.39])
    assert select_candidate(table) == 0


def test_step_two_picks_lowest_gece_then_logloss_on_ties():
    table = _table(
        [0.80, 0.80, 0.80], [0.0200, 0.0205, 0.0300], [0.50, 0.40, 0.30]
    )
    # GECE within 0.001 of 0.0200 is a tie: rows 0 and 1. Lower log-loss wins.
    assert select_candidate(table) == 1


def test_missing_gece_counts_as_worst():
    table = _table([0.80, 0.80], [np.nan, 0.05], [0.4, 0.4])
    assert select_candidate(table) == 1


def test_logloss_method_ignores_gece():
    table = _table([0.80, 0.80], [0.001, 0.5], [0.45, 0.30])
    assert select_candidate(table, method="logloss") == 1
