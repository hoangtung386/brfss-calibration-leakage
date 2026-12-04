"""Exact deduplication and feature-signature groups."""

from __future__ import annotations

import numpy as np
import pandas as pd

from diabetes.data.load import FEATURES, ID_COLUMN, TARGET


def dedup_exact(df: pd.DataFrame) -> pd.DataFrame:
    """Drop rows duplicated on features and label.

    ``id_row`` is the row index in the deduplicated frame. The original ``ID``
    is kept as ``orig_id`` so rows can be traced back.
    """
    out = df.drop_duplicates(subset=[*FEATURES, TARGET], keep="first")
    out = out.rename(columns={ID_COLUMN: "orig_id"}).reset_index(drop=True)
    out.insert(0, "id_row", np.arange(len(out)))
    return out


def signature_groups(df: pd.DataFrame) -> np.ndarray:
    """Return one integer group id per distinct feature vector.

    Rows with equal features but different labels share a group, so they
    cannot fall on both sides of a split.
    """
    return df.groupby(FEATURES, sort=False).ngroup().to_numpy()
