"""Leakage audit (protocol sec. 9): dedup and split choice effects on AUROC.

A fixed LightGBM (no tuning) is fit on the first outer fold of each setting:
dedup none or exact, crossed with a random stratified split or the
signature-grouped split. The gap between settings is the measured leakage.
"""

from __future__ import annotations

import pandas as pd
from lightgbm import LGBMClassifier
from sklearn.model_selection import StratifiedKFold

from diabetes.data.dedup import dedup_exact, signature_groups
from diabetes.data.load import FEATURES, TARGET
from diabetes.data.splits import make_folds
from diabetes.metrics.discrimination import auroc


def audit(
    raw_df: pd.DataFrame,
    seed: int = 0,
    n_splits: int = 5,
    n_estimators: int = 300,
) -> pd.DataFrame:
    """AUROC on the first test fold for each (dedup, split) setting."""
    rows = []
    for dedup in ("none", "exact"):
        if dedup == "none":
            df = raw_df.reset_index(drop=True)
        else:
            df = dedup_exact(raw_df)
        X, y = df[FEATURES], df[TARGET].to_numpy()
        for split in ("random", "signature"):
            if split == "random":
                tr, te = next(
                    StratifiedKFold(
                        n_splits, shuffle=True, random_state=seed
                    ).split(X, y)
                )
            else:
                tr, te = make_folds(y, signature_groups(df), n_splits, seed)[0]
            model = LGBMClassifier(
                n_estimators=n_estimators,
                verbose=-1,
                random_state=seed,
                n_jobs=8,
            )
            model.fit(X.iloc[tr], y[tr])
            p = model.predict_proba(X.iloc[te])[:, 1]
            rows.append(
                {
                    "dedup": dedup,
                    "split": split,
                    "n_test": len(te),
                    "auroc": auroc(y[te], p),
                }
            )
    return pd.DataFrame(rows)
