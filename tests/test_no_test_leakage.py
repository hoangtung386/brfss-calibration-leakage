"""Fit stages never see test rows; selection is reproducible (sec. 5.4, 9)."""

import inspect

import numpy as np
import pandas as pd

from diabetes.data.groups import cell_index
from diabetes.experiments import evaluate, fold
from diabetes.experiments.evaluate import predict_test
from diabetes.experiments.fold import fit_fold, inner_split
from diabetes.metrics.operating import threshold_for_sensitivity


def _fit(synth, protocol, model_spec, n=2000, seed=0):
    labels = synth["labels"].iloc[:n].reset_index(drop=True)
    return fit_fold(
        synth["X"].iloc[:n],
        synth["y"][:n],
        synth["groups"][:n],
        labels,
        "logreg",
        model_spec("logreg"),
        {},
        protocol,
        seed,
    )


def test_no_test_in_fit():
    """Only ``predict_test`` takes test rows; fitting has no such input."""
    for func in (fit_fold, inner_split):
        assert "X_test" not in inspect.signature(func).parameters
    assert "X_test" in inspect.signature(predict_test).parameters
    assert "X_test" in inspect.signature(evaluate.predict_test).parameters
    assert "X_test" not in inspect.getsource(fold)


def test_seed_reproducible(synth, protocol, model_spec):
    a = _fit(synth, protocol, model_spec, seed=0)
    b = _fit(synth, protocol, model_spec, seed=0)
    assert a.params == b.params
    assert a.state == b.state
    assert a.thresholds == b.thresholds


def test_predictions_reproducible(synth, protocol, model_spec):
    X = synth["X"]
    test_rows = X.iloc[2000:2500]
    labels = synth["labels"].iloc[2000:2500].reset_index(drop=True)
    ids = np.arange(500)
    fits = [_fit(synth, protocol, model_spec) for _ in range(2)]
    frames = [
        predict_test(
            f, test_rows, synth["y"][2000:2500], ids, labels, seed=0, fold=0
        )
        for f in fits
    ]
    pd.testing.assert_frame_equal(frames[0], frames[1])


def test_thresholds_from_validation_only(synth, protocol, model_spec):
    fit = _fit(synth, protocol, model_spec)
    tr, va = inner_split(
        synth["y"][:2000], synth["groups"][:2000], protocol, 0
    )
    X_va = synth["X"].iloc[:2000].reset_index(drop=True).iloc[va]
    p = fit.calibrators[fit.state].predict(
        fit.model.predict_proba(X_va), cell_index(X_va)
    )
    for target, value in fit.thresholds.items():
        expected = threshold_for_sensitivity(synth["y"][:2000][va], p, target)
        assert value == expected
