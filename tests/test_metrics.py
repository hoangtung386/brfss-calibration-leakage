"""Metrics against known answers (protocol sec. 7, 9)."""

import numpy as np
import pandas as pd
import pytest

from diabetes.metrics.calibration import (
    brier,
    ece,
    logloss,
    observed_expected,
    slope_intercept,
)
from diabetes.metrics.decision import net_benefit, treat_all_net_benefit
from diabetes.metrics.discrimination import auprc, auroc
from diabetes.metrics.fairness import GroupEce, group_table
from diabetes.metrics.operating import (
    operating_point,
    threshold_for_sensitivity,
)


def test_metrics_known_answer():
    y = np.array([0, 0, 1, 1])
    assert auroc(y, np.array([0.1, 0.2, 0.8, 0.9])) == 1.0
    assert auroc(y, np.array([0.9, 0.8, 0.2, 0.1])) == 0.0
    assert auprc(y, np.array([0.1, 0.2, 0.8, 0.9])) == 1.0
    # Ranking 0.8 (pos), 0.4 (neg), 0.35 (pos), 0.1 (neg): precision 1 at
    # recall 0.5, then 2/3 at recall 1. AP = 0.5 * 1 + 0.5 * 2/3 = 5/6.
    ranked = np.array([0.1, 0.4, 0.35, 0.8])
    assert auprc(y, ranked) == pytest.approx(5 / 6)
    assert np.isnan(auprc(np.zeros(4), ranked))
    # Positives 0.2 and 0.9 against negatives 0.1 and 0.8: 3 of 4 pairs.
    assert (
        auroc(np.array([0, 1, 0, 1]), np.array([0.1, 0.2, 0.8, 0.9])) == 0.75
    )
    y = np.array([0, 1, 0, 1])
    assert brier(y, np.array([0.0, 1.0, 0.0, 1.0])) == 0.0
    assert ece(y, np.array([0.0, 1.0, 0.0, 1.0])) == 0.0
    assert ece(np.array([1, 1]), np.array([0.0, 0.0])) == 1.0
    # Four rows in one bin (p = 0.5), one event: |0.25 - 0.5| = 0.25.
    assert ece(np.array([1, 0, 0, 0]), np.full(4, 0.5)) == pytest.approx(0.25)
    assert observed_expected(np.array([1, 0]), np.array([0.5, 0.5])) == 1.0
    assert logloss(np.array([1]), np.array([0.5])) == pytest.approx(np.log(2))


def test_net_benefit_known():
    y = np.array([1, 1, 0, 0])
    p = np.array([0.9, 0.9, 0.1, 0.1])
    assert net_benefit(y, p, 0.5) == 0.5
    assert treat_all_net_benefit(y, 0.5) == 0.0
    with pytest.raises(ValueError):
        net_benefit(y, p, 1.0)


def test_operating_point_known():
    y = np.array([1, 1, 0, 0])
    p = np.array([0.9, 0.2, 0.8, 0.1])
    out = operating_point(y, p, 0.5)
    assert out["sensitivity"] == 0.5 and out["specificity"] == 0.5
    assert out["fn"] == 1 and out["fp"] == 1


def test_threshold_reaches_target_sensitivity():
    rng = np.random.default_rng(0)
    y = rng.integers(0, 2, 1000)
    p = np.clip(0.3 * y + rng.random(1000) * 0.7, 0, 1)
    t = threshold_for_sensitivity(y, p, 0.9)
    assert np.mean(p[y == 1] >= t) >= 0.9


def test_slope_intercept_well_calibrated():
    rng = np.random.default_rng(0)
    p = rng.uniform(0.05, 0.95, 20000)
    y = (rng.random(20000) < p).astype(int)
    slope, intercept = slope_intercept(y, p)
    assert abs(slope - 1) < 0.05 and abs(intercept) < 0.05
    assert abs(observed_expected(y, p) - 1) < 0.02


def test_group_eligibility_and_gece():
    """Groups need 200 positives and 200 negatives to enter GECE."""
    rng = np.random.default_rng(0)
    group = np.array(["big"] * 1000 + ["small"] * 100)
    labels = pd.DataFrame({"income_group": group})
    p = rng.random(1100)
    y = (rng.random(1100) < p).astype(int)
    table = group_table(y, p, labels, ["income_group"], min_class_rows=50)
    assert not table.set_index("group").loc["small", "eligible"]
    gece = GroupEce(labels, ["income_group"], y, min_class_rows=50)
    assert len(gece.names) == 1
    assert gece(y, p) == table.set_index("group").loc["big", "ece"]


def test_gece_known_value():
    """Two eligible groups: one calibrated (ECE 0), one with ECE 0.4."""
    labels = pd.DataFrame({"g": ["a"] * 400 + ["b"] * 400})
    y = np.array([1] * 200 + [0] * 200 + [1] * 200 + [0] * 200)
    p = np.concatenate([np.full(400, 0.5), np.full(400, 0.5)])
    gece = GroupEce(labels, ["g"], y, min_class_rows=200)
    assert gece(y, p) == pytest.approx(0.0)
    p_bad = np.concatenate([np.full(400, 0.5), np.full(400, 0.9)])
    assert gece(y, p_bad) == pytest.approx(0.4)
