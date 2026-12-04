"""The only place that reads test features. Called once per fold, after
``fit_fold`` has returned and its selection has been written to disk."""

from __future__ import annotations

import numpy as np
import pandas as pd

from diabetes.data.groups import cell_index
from diabetes.experiments.fold import FoldFit


def predict_test(
    fit: FoldFit,
    X_test: pd.DataFrame,
    y_test: np.ndarray,
    id_rows: np.ndarray,
    labels_test: pd.DataFrame,
    seed: int,
    fold: int,
) -> pd.DataFrame:
    """Predict the test fold in every calibration state of ``fit``.

    Every state is written, with ``selected`` marking the one chosen on
    validation. Test rows are never used to choose among states.
    """
    p_raw = fit.model.predict_proba(X_test)
    cells = cell_index(X_test)
    labels = labels_test.reset_index(drop=True)
    frames = []
    for state, calibrator in fit.calibrators.items():
        frame = pd.DataFrame(
            {
                "id_row": np.asarray(id_rows),
                "seed": seed,
                "fold": fold,
                "model": fit.model_name,
                "state": state,
                "selected": state == fit.state,
                "y": np.asarray(y_test),
                "p": calibrator.predict(p_raw, cells),
                "p_raw": p_raw,
                "cell": cells,
            }
        )
        frames.append(pd.concat([frame, labels], axis=1))
    return pd.concat(frames, ignore_index=True)
