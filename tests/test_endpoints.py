"""Endpoint statistics keep group membership under bootstrap resampling."""

import numpy as np
import pandas as pd

from diabetes.metrics.fairness import GroupEce
from diabetes.reporting.endpoints import e1_difference, e2_difference


def _data(n=20000, seed=0):
    rng = np.random.default_rng(seed)
    labels = pd.DataFrame({"g": rng.integers(0, 2, n).astype(str)})
    p = rng.uniform(0.05, 0.95, n)
    y = (rng.random(n) < p).astype(int)
    # The shift depends on the group, so a group mix-up changes GECE.
    p_shift = np.clip(p + 0.15 * (labels["g"] == "1"), 0, 1)
    return labels, y, p, p_shift


def test_gece_resample_keeps_group_membership():
    labels, y, p, p_shift = _data()
    gece = GroupEce(labels, ["g"], y, min_class_rows=200)
    perm = np.random.default_rng(1).permutation(len(y))
    assert np.isclose(gece(y, p_shift, perm), gece(y, p_shift))


def test_e2_difference_on_all_rows_matches_full_sample():
    labels, y, p, p_shift = _data()
    gece = GroupEce(labels, ["g"], y, min_class_rows=200)
    all_rows = np.arange(len(y))
    diff = e2_difference(gece, y, p_shift, p, all_rows)
    assert np.isclose(diff, gece(y, p_shift) - gece(y, p))


def test_e2_resample_uses_the_row_groups():
    """Resampled rows get the same groups as in the full sample.

    The old statistic passed resampled arrays without their row index, so the
    masks were applied to the wrong rows. Resampling every row once in a new
    order must give the full-sample value.
    """
    labels, y, p, p_shift = _data()
    gece = GroupEce(labels, ["g"], y, min_class_rows=200)
    perm = np.random.default_rng(2).permutation(len(y))
    assert np.isclose(
        e2_difference(gece, y, p_shift, p, perm),
        e2_difference(gece, y, p_shift, p),
    )


def test_e1_difference_is_zero_for_identical_models():
    rng = np.random.default_rng(0)
    y = rng.integers(0, 2, 500)
    p = rng.random(500)
    assert e1_difference(y, p, p, np.arange(500)) == 0


def test_evaluate_endpoints_wiring():
    """E2 is wired through the group-aware statistic and returns a CI."""
    from diabetes.reporting.endpoints import evaluate_endpoints

    labels, y, p, p_shift = _data(n=4000)
    rows = []
    for model, prob in [("ordcal", p_shift), ("lightgbm", p), ("logreg", p)]:
        frame = labels.assign(
            id_row=np.arange(len(y)),
            model=model,
            seed=0,
            selected=True,
            y=y,
            p=prob,
        )
        rows.append(frame)
    predictions = pd.concat(rows, ignore_index=True)
    protocol = {
        "bootstrap": {"n_boot": 30, "alpha": 0.05},
        "endpoints": {"e1_margin": -0.005, "e3_thresholds": [0.1, 0.2]},
        "ece": {"factors": ["g"], "min_class_rows": 200, "n_bins": 10},
    }
    report = evaluate_endpoints(
        predictions, {0: "lightgbm"}, "lightgbm", protocol
    )
    e2 = report["per_seed"][0]["E2"]
    assert e2["low"] <= e2["diff"] <= e2["high"]
    assert e2["diff"] > 0  # ORDCAL here is the shifted, worse model
