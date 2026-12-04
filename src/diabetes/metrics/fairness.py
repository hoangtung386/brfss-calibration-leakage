"""Subgroup calibration with the size rule of protocol sec. 7.3.

A group is ECE-eligible when it has at least ``min_class_rows`` positives and
``min_class_rows`` negatives. Slope and intercept are reported for every
group with both classes; ECE and GECE use eligible groups only.
"""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np
import pandas as pd

from diabetes.metrics.calibration import (
    ece,
    observed_expected,
    slope_intercept,
)
from diabetes.metrics.discrimination import auprc, auroc, has_both_classes

MIN_CLASS_ROWS = 200


def is_eligible(n_pos: int, n_neg: int, min_class_rows: int) -> bool:
    """Protocol sec. 7.3: enough positives and enough negatives."""
    return n_pos >= min_class_rows and n_neg >= min_class_rows


class GroupEce:
    """Worst-group ECE over fixed masks, for repeated use in bootstraps.

    Eligibility is decided once, on the sample given at construction, so a
    bootstrap resample is scored with the same groups as the full sample.
    """

    def __init__(
        self,
        labels: pd.DataFrame,
        factors: Sequence[str],
        y: np.ndarray,
        min_class_rows: int = MIN_CLASS_ROWS,
        n_bins: int = 10,
    ) -> None:
        y = np.asarray(y)
        self.n_bins = n_bins
        self.masks: list[np.ndarray] = []
        self.names: list[str] = []
        for factor in factors:
            for level in sorted(labels[factor].unique()):
                mask = (labels[factor] == level).to_numpy()
                n_pos = int(y[mask].sum())
                n_neg = int(mask.sum() - n_pos)
                if is_eligible(n_pos, n_neg, min_class_rows):
                    self.masks.append(mask)
                    self.names.append(f"{factor}={level}")

    def __call__(
        self, y: np.ndarray, p: np.ndarray, idx: np.ndarray | None = None
    ) -> float:
        """GECE on the full arrays, or on rows ``idx`` (with repeats).

        With ``idx``, the group masks are indexed the same way, so a row
        keeps its group in a resample.
        """
        y, p = np.asarray(y), np.asarray(p)
        if not self.masks:
            return float("nan")
        values = []
        for mask in self.masks:
            if idx is None:
                sel = mask
                yy, pp = y[sel], p[sel]
            else:
                sel = mask[idx]
                yy, pp = y[idx][sel], p[idx][sel]
            values.append(ece(yy, pp, self.n_bins))
        return float(max(values))


def group_table(
    y: np.ndarray,
    p: np.ndarray,
    labels: pd.DataFrame,
    factors: Sequence[str],
    min_class_rows: int = MIN_CLASS_ROWS,
) -> pd.DataFrame:
    """Per-group counts, eligibility and calibration metrics."""
    y, p = np.asarray(y), np.asarray(p)
    rows = []
    for factor in factors:
        for level in sorted(labels[factor].unique()):
            mask = (labels[factor] == level).to_numpy()
            yy, pp = y[mask], p[mask]
            n_pos = int(yy.sum())
            n_neg = int(mask.sum() - n_pos)
            eligible = is_eligible(n_pos, n_neg, min_class_rows)
            row = {
                "factor": factor,
                "group": level,
                "n": int(mask.sum()),
                "n_pos": n_pos,
                "n_neg": n_neg,
                "eligible": eligible,
                "ece": np.nan,
                "slope": np.nan,
                "intercept": np.nan,
                "o_e": np.nan,
                "auroc": np.nan,
                "auprc": np.nan,
            }
            if has_both_classes(yy):
                row["slope"], row["intercept"] = slope_intercept(yy, pp)
                row["o_e"] = observed_expected(yy, pp)
                row["auroc"] = auroc(yy, pp)
                row["auprc"] = auprc(yy, pp)
            if eligible:
                row["ece"] = ece(yy, pp)
            rows.append(row)
    return pd.DataFrame(rows)
