"""Two-step selection rule of protocol sec. 5.3.

Step 1 keeps candidates whose validation AUROC is within ``auroc_tolerance``
of the best. Step 2 picks the lowest worst-group ECE among them. Candidates
whose GECE lies within ``gece_tie_tolerance`` of the lowest are tied, and the
tie goes to the lower validation log-loss.

``method="logloss"`` selects by validation log-loss only (logistic
regression, protocol sec. 5.1).
"""

from __future__ import annotations

import numpy as np
import pandas as pd


def select_candidate(
    table: pd.DataFrame,
    method: str = "gece",
    auroc_tolerance: float = 0.005,
    gece_tie_tolerance: float = 0.001,
) -> int:
    """Return the row position of the chosen candidate.

    ``table`` needs columns ``auroc``, ``gece`` and ``logloss``. A missing
    GECE (no group large enough) counts as worst.
    """
    table = table.reset_index(drop=True)
    if method == "logloss":
        return int(table["logloss"].idxmin())
    if method != "gece":
        raise ValueError(f"Unknown selection method '{method}'")
    best_auroc = table["auroc"].max()
    eligible = table[table["auroc"] >= best_auroc - auroc_tolerance]
    gece = eligible["gece"].fillna(np.inf)
    lowest = gece.min()
    tied = eligible[gece <= lowest + gece_tie_tolerance]
    return int(tied["logloss"].idxmin())
