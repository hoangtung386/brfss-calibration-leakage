"""The three calibration states of a baseline (protocol sec. 6).

ORDCAL has no post-hoc step and reports its raw probability.
"""

from __future__ import annotations

import numpy as np

from diabetes.calibration.isotonic import CellIsotonic, GlobalIsotonic

STATES = ("raw", "isotonic_global", "isotonic_cell")


class StateCalibrator:
    """Map raw probabilities to one state. Fit on validation rows only."""

    def __init__(self, state: str, cell_min_rows: int = 500) -> None:
        if state not in STATES:
            raise ValueError(f"state must be one of {STATES}")
        self.state = state
        self.cell_min_rows = cell_min_rows

    def fit(
        self, p: np.ndarray, y: np.ndarray, cells: np.ndarray
    ) -> StateCalibrator:
        if self.state == "isotonic_global":
            self.model_ = GlobalIsotonic().fit(p, y)
        elif self.state == "isotonic_cell":
            self.model_ = CellIsotonic(self.cell_min_rows).fit(p, y, cells)
        return self

    def predict(self, p: np.ndarray, cells: np.ndarray) -> np.ndarray:
        if self.state == "raw":
            return np.asarray(p, dtype=float)
        return np.asarray(self.model_.predict(p, cells), dtype=float)
