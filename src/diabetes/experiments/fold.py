"""Fit stage for one (model, seed, fold). Test rows are never an input here.

Steps (protocol sec. 3, 5 and 6):
1. Split the fit set into train and validation (grouped, 80/20).
2. Fit every candidate configuration on train, with early stopping on
   validation where the model uses it.
3. Pick one candidate with the rule of sec. 5.3 (or log-loss for logreg).
4. For baselines, fit the three calibration states on validation and pick
   one with the same rule. ORDCAL keeps its raw probability.
5. Choose the sensitivity thresholds on validation.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any

import numpy as np
import pandas as pd

from diabetes.calibration import STATES, StateCalibrator
from diabetes.data.groups import cell_index
from diabetes.data.splits import split_inner
from diabetes.metrics.calibration import logloss
from diabetes.metrics.discrimination import auroc
from diabetes.metrics.fairness import GroupEce
from diabetes.metrics.operating import threshold_for_sensitivity
from diabetes.models.base import BaseModel
from diabetes.models.registry import build_model
from diabetes.tuning import candidate_configs, select_candidate


@dataclass
class FoldFit:
    """Everything the test stage needs. Built before any test row is read."""

    model_name: str
    params: dict[str, Any]
    model: BaseModel
    calibrators: dict[str, StateCalibrator]
    state: str
    thresholds: dict[float, float]
    search: pd.DataFrame = field(default_factory=pd.DataFrame)
    validation: dict[str, Any] = field(default_factory=dict)


def inner_split(
    y_fit: np.ndarray,
    groups_fit: np.ndarray,
    protocol: Mapping[str, Any],
    seed: int,
) -> tuple[np.ndarray, np.ndarray]:
    """Train and validation positions inside one fit set."""
    return split_inner(
        np.arange(len(y_fit)),
        y_fit,
        groups_fit,
        protocol["inner_fraction"],
        seed,
    )


def _finalise(
    model: BaseModel,
    X_va: pd.DataFrame,
    y_va: np.ndarray,
    labels_va: pd.DataFrame,
    cells_va: np.ndarray,
    model_name: str,
    protocol: Mapping[str, Any],
    fixed_state: str | None = None,
) -> tuple[
    dict[str, StateCalibrator], str, dict[float, float], pd.DataFrame, int
]:
    """Fit the calibration states on validation and pick one.

    With ``fixed_state`` the choice is not made again: a frozen refit must
    use the state recorded before the test fold was read.
    """
    tuning = protocol["tuning"]
    p_raw = model.predict_proba(X_va)
    states = ("raw",) if model_name == "ordcal" else STATES
    cell_min = protocol["calibration"]["cell_min_rows"]
    calibrators = {
        s: StateCalibrator(s, cell_min).fit(p_raw, y_va, cells_va)
        for s in states
    }
    gece_va = GroupEce(
        labels_va,
        protocol["ece"]["factors"],
        y_va,
        min_class_rows=protocol["ece"]["min_class_rows"],
        n_bins=protocol["ece"]["n_bins"],
    )
    rows = []
    for s in states:
        p = calibrators[s].predict(p_raw, cells_va)
        rows.append(
            {
                "state": s,
                "auroc": auroc(y_va, p),
                "gece": gece_va(y_va, p),
                "logloss": logloss(y_va, p),
            }
        )
    table = pd.DataFrame(rows)
    if fixed_state is None:
        chosen = select_candidate(
            table,
            "gece",
            tuning["auroc_tolerance"],
            tuning["gece_tie_tolerance"],
        )
        state = states[chosen]
    else:
        if fixed_state not in states:
            raise ValueError(
                f"{model_name}: frozen state {fixed_state!r} not in {states}"
            )
        state = fixed_state
        chosen = states.index(state)
    p_sel = calibrators[state].predict(p_raw, cells_va)
    thresholds = {
        float(s): threshold_for_sensitivity(y_va, p_sel, s)
        for s in protocol["sensitivity_targets"]
    }
    return calibrators, state, thresholds, table, chosen


def fit_fold(
    X_fit: pd.DataFrame,
    y_fit: np.ndarray,
    groups_fit: np.ndarray,
    labels_fit: pd.DataFrame,
    model_name: str,
    spec: Mapping[str, Any],
    base_params: Mapping[str, Any],
    protocol: Mapping[str, Any],
    seed: int,
) -> FoldFit:
    """Tune, select and calibrate using the fit set only.

    ``labels_fit`` holds the subgroup labels of each fit row, with the same
    row order as ``X_fit``.
    """
    X_fit = X_fit.reset_index(drop=True)
    y_fit = np.asarray(y_fit)
    tr, va = inner_split(y_fit, groups_fit, protocol, seed)
    X_tr, y_tr = X_fit.iloc[tr], y_fit[tr]
    X_va, y_va = X_fit.iloc[va], y_fit[va]
    labels_va = labels_fit.iloc[va].reset_index(drop=True)
    cells_va = cell_index(X_va)

    tuning = protocol["tuning"]
    gece_va = GroupEce(
        labels_va,
        protocol["ece"]["factors"],
        y_va,
        min_class_rows=protocol["ece"]["min_class_rows"],
        n_bins=protocol["ece"]["n_bins"],
    )
    candidates = candidate_configs(spec, tuning["n_iter"], seed)
    rows, models = [], []
    for i, candidate in enumerate(candidates):
        model = build_model(model_name, seed, **{**base_params, **candidate})
        model.fit(X_tr, y_tr, X_va, y_va)
        p_va = model.predict_proba(X_va)
        rows.append(
            {
                "candidate": i,
                **candidate,
                "auroc": auroc(y_va, p_va),
                "gece": gece_va(y_va, p_va),
                "logloss": logloss(y_va, p_va),
                "best_iteration": model.best_iteration,
            }
        )
        models.append(model)
    search = pd.DataFrame(rows)
    best = select_candidate(
        search,
        spec.get("selection", "gece"),
        tuning["auroc_tolerance"],
        tuning["gece_tie_tolerance"],
    )
    model = models[best]
    calibrators, state, thresholds, state_table, chosen = _finalise(
        model, X_va, y_va, labels_va, cells_va, model_name, protocol
    )
    search["selected"] = np.arange(len(search)) == best
    validation = {
        **state_table.iloc[chosen].to_dict(),
        "candidate": int(best),
        "best_iteration": model.best_iteration,
    }
    return FoldFit(
        model_name=model_name,
        params=dict(candidates[best]),
        model=model,
        calibrators=calibrators,
        state=state,
        thresholds=thresholds,
        search=search,
        validation=validation,
    )


def fit_frozen(
    X_fit: pd.DataFrame,
    y_fit: np.ndarray,
    groups_fit: np.ndarray,
    labels_fit: pd.DataFrame,
    model_name: str,
    spec: Mapping[str, Any],
    protocol: Mapping[str, Any],
    seed: int,
    record: Mapping[str, Any],
) -> FoldFit:
    """Refit one configuration already chosen on validation (protocol 5.4).

    ``record`` is a freeze record written to ``results/selection/`` before
    any test row was read. No candidate search happens here and the
    calibration state is the frozen one, so this cannot select on test.
    """
    X_fit = X_fit.reset_index(drop=True)
    y_fit = np.asarray(y_fit)
    tr, va = inner_split(y_fit, groups_fit, protocol, seed)
    X_tr, y_tr = X_fit.iloc[tr], y_fit[tr]
    X_va, y_va = X_fit.iloc[va], y_fit[va]
    labels_va = labels_fit.iloc[va].reset_index(drop=True)
    cells_va = cell_index(X_va)

    params = dict(record["params"])
    model = build_model(
        model_name, seed, **{**spec.get("params", {}), **params}
    )
    model.fit(X_tr, y_tr, X_va, y_va)
    calibrators, state, thresholds, state_table, _ = _finalise(
        model,
        X_va,
        y_va,
        labels_va,
        cells_va,
        model_name,
        protocol,
        fixed_state=record["state"],
    )
    validation = {
        **state_table[state_table["state"] == state].iloc[0].to_dict(),
        "candidate": int(record.get("candidate", 0)),
        "best_iteration": model.best_iteration,
        "frozen": True,
    }
    return FoldFit(
        model_name=model_name,
        params=params,
        model=model,
        calibrators=calibrators,
        state=state,
        thresholds=thresholds,
        search=pd.DataFrame([{**params, "candidate": 0, "selected": True}]),
        validation=validation,
    )
