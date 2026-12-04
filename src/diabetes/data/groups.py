"""Subgroup labels and the income x education x age cell index.

Bin edges and labels come from ``configs/groups.yaml``. The 45 cells are
``income x education x age`` (3 x 3 x 5), numbered in that order.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from diabetes.io import load_yaml

GROUPS_PATH = Path(__file__).resolve().parents[3] / "configs" / "groups.yaml"
CELL_FACTORS = ("income_group", "education_group", "age_group")


def load_group_specs(path: str | Path = GROUPS_PATH) -> dict:
    """Read the subgroup definitions."""
    return load_yaml(path)


def subgroup_labels(
    df: pd.DataFrame, specs: dict | None = None
) -> pd.DataFrame:
    """One string label column per subgroup, aligned with ``df``'s index."""
    specs = specs or load_group_specs()
    labels = {}
    for name, spec in specs.items():
        if not isinstance(spec, dict) or "column" not in spec:
            continue
        cut = pd.cut(
            df[spec["column"]], bins=spec["bins"], labels=spec["labels"]
        )
        labels[name] = cut.astype(str).to_numpy()
    return pd.DataFrame(labels, index=df.index)


def _factor_codes(df: pd.DataFrame, specs: dict) -> tuple[np.ndarray, ...]:
    codes, sizes = [], []
    for name in CELL_FACTORS:
        spec = specs[name]
        code = pd.cut(
            df[spec["column"]], bins=spec["bins"], labels=False
        ).to_numpy()
        if pd.isna(code).any():
            raise ValueError(f"Values outside the bins of {name}")
        codes.append(code.astype(int))
        sizes.append(len(spec["labels"]))
    return tuple(codes), tuple(sizes)


def cell_index(df: pd.DataFrame, specs: dict | None = None) -> np.ndarray:
    """Integer cell id in ``[0, n_cells)`` for each row of ``df``."""
    specs = specs or load_group_specs()
    (inc, edu, age), (_, n_edu, n_age) = _factor_codes(df, specs)
    return (inc * n_edu + edu) * n_age + age


def cell_parent(cells: np.ndarray, specs: dict | None = None) -> np.ndarray:
    """Income x education index of each cell (the fallback level)."""
    specs = specs or load_group_specs()
    n_age = len(specs["age_group"]["labels"])
    return np.asarray(cells) // n_age


def n_cells(specs: dict | None = None) -> int:
    """Number of cells: the product of the three factor sizes."""
    specs = specs or load_group_specs()
    return int(np.prod([len(specs[name]["labels"]) for name in CELL_FACTORS]))
