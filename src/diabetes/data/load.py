"""Read the original CSV and check its schema."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

TARGET = "Diabetes_binary"
ID_COLUMN = "ID"
FEATURES = [
    "HighBP",
    "HighChol",
    "CholCheck",
    "BMI",
    "Smoker",
    "Stroke",
    "HeartDiseaseorAttack",
    "PhysActivity",
    "Fruits",
    "Veggies",
    "HvyAlcoholConsump",
    "AnyHealthcare",
    "NoDocbcCost",
    "GenHlth",
    "MentHlth",
    "PhysHlth",
    "DiffWalk",
    "Sex",
    "Age",
    "Education",
    "Income",
]


def validate_schema(df: pd.DataFrame) -> None:
    """Raise ValueError if columns are missing, values are null or the label
    is not binary."""
    missing = [c for c in [ID_COLUMN, TARGET, *FEATURES] if c not in df]
    if missing:
        raise ValueError(f"Missing columns: {missing}")
    if df[[TARGET, *FEATURES]].isna().any().any():
        raise ValueError("Dataset contains missing values")
    if not set(df[TARGET].unique()) <= {0, 1}:
        raise ValueError(f"{TARGET} must be binary")


def load_original(path: str | Path) -> pd.DataFrame:
    """Load ``original.csv`` and check its schema."""
    df = pd.read_csv(path)
    validate_schema(df)
    return df
