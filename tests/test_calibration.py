"""Isotonic states fitted on validation rows, with cell fallback (sec. 6.2)."""

import numpy as np

from diabetes.calibration import CellIsotonic, GlobalIsotonic, StateCalibrator


def _miscalibrated(n=20000, seed=0):
    rng = np.random.default_rng(seed)
    true_p = rng.uniform(0.05, 0.6, n)
    y = (rng.random(n) < true_p).astype(int)
    raw = np.clip(true_p * 1.5, 0, 1)
    cells = rng.integers(0, 45, n)
    return raw, y, cells


def test_raw_state_is_identity():
    raw, y, cells = _miscalibrated()
    cal = StateCalibrator("raw").fit(raw, y, cells)
    assert np.array_equal(cal.predict(raw, cells), raw)


def test_global_isotonic_fixes_miscalibration():
    raw, y, cells = _miscalibrated()
    fixed = (
        StateCalibrator("isotonic_global")
        .fit(raw, y, cells)
        .predict(raw, cells)
    )
    assert abs(fixed.sum() / y.sum() - 1) < 0.02


def test_cell_isotonic_falls_back_to_global_when_cells_are_small():
    raw, y, cells = _miscalibrated(n=2000)
    # cell_min_rows above the sample size: no cell or parent map exists.
    model = CellIsotonic(cell_min_rows=10**6).fit(raw, y, cells)
    assert not model.cell_maps_ and not model.parent_maps_
    global_only = GlobalIsotonic().fit(raw, y).predict(raw)
    assert np.allclose(model.predict(raw, cells), global_only)


def test_cell_isotonic_uses_cell_maps_when_large_enough():
    raw, y, cells = _miscalibrated(n=60000)
    model = CellIsotonic(cell_min_rows=500).fit(raw, y, cells)
    assert len(model.cell_maps_) == 45
    fixed = model.predict(raw, cells)
    assert abs(fixed.sum() / y.sum() - 1) < 0.02


def test_unknown_state_rejected():
    try:
        StateCalibrator("platt")
    except ValueError:
        return
    raise AssertionError("Platt must not be an available state")
