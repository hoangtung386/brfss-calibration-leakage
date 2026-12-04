"""Isotonic recalibrators fitted on validation rows only.

``CellIsotonic`` fits one isotonic map per income x education x age cell with
at least ``cell_min_rows`` validation rows. A smaller cell falls back to its
income x education parent, then to the global map (protocol sec. 6.2).
"""

from __future__ import annotations

import numpy as np
from sklearn.isotonic import IsotonicRegression

from diabetes.data.groups import cell_parent


class GlobalIsotonic:
    """One isotonic map on the raw probability."""

    def fit(self, p: np.ndarray, y: np.ndarray) -> GlobalIsotonic:
        self.iso_ = IsotonicRegression(out_of_bounds="clip", y_min=0, y_max=1)
        self.iso_.fit(p, y)
        return self

    def predict(
        self, p: np.ndarray, cells: np.ndarray | None = None
    ) -> np.ndarray:
        return self.iso_.predict(p)


class CellIsotonic:
    """Cell-wise isotonic maps with parent and global fallback."""

    def __init__(self, cell_min_rows: int = 500) -> None:
        self.cell_min_rows = cell_min_rows

    def fit(
        self, p: np.ndarray, y: np.ndarray, cells: np.ndarray
    ) -> CellIsotonic:
        p, y, cells = np.asarray(p), np.asarray(y), np.asarray(cells)
        self.global_ = GlobalIsotonic().fit(p, y)
        self.cell_maps_ = self._fit_level(p, y, cells)
        parents = cell_parent(cells)
        self.parent_maps_ = self._fit_level(p, y, parents)
        return self

    def _fit_level(self, p, y, keys) -> dict[int, GlobalIsotonic]:
        maps = {}
        for key in np.unique(keys):
            mask = keys == key
            if mask.sum() >= self.cell_min_rows:
                maps[int(key)] = GlobalIsotonic().fit(p[mask], y[mask])
        return maps

    def predict(self, p: np.ndarray, cells: np.ndarray) -> np.ndarray:
        p, cells = np.asarray(p), np.asarray(cells)
        out = self.global_.predict(p)
        parents = cell_parent(cells)
        for key in np.unique(cells):
            mask = cells == key
            if int(key) in self.cell_maps_:
                out[mask] = self.cell_maps_[int(key)].predict(p[mask])
            elif int(parents[mask][0]) in self.parent_maps_:
                parent = int(parents[mask][0])
                out[mask] = self.parent_maps_[parent].predict(p[mask])
        return out
