"""Models: fit, early stopping, predictions and the registry."""

import numpy as np
import pytest

from diabetes.models.ordcal import ORDCAL
from diabetes.models.registry import MODELS, build_model

SEEDED = {
    "lightgbm": "random_state",
    "xgboost": "random_state",
    "catboost": "random_seed",
    "ordcal": "seed",
}


def test_registry_has_only_protocol_models():
    assert set(MODELS) == {
        "logreg",
        "lightgbm",
        "xgboost",
        "catboost",
        "ordcal",
    }
    with pytest.raises(KeyError):
        build_model("not_a_model")


@pytest.mark.parametrize("name", ["logreg", "lightgbm", "xgboost", "catboost"])
def test_baselines_fit_and_predict(synth, name):
    X, y = synth["X"], synth["y"]
    tr, va = slice(0, 3000), slice(3000, None)
    params = {"C": 1.0} if name == "logreg" else {}
    model = build_model(name, **params).fit(
        X.iloc[tr], y[tr], X.iloc[va], y[va]
    )
    p = model.predict_proba(X.iloc[va])
    assert p.shape == (len(y) - 3000,)
    assert ((p >= 0) & (p <= 1)).all()
    if name != "logreg":
        assert 1 <= model.best_iteration <= 2000


def test_gradient_boosting_requires_validation(synth):
    X, y = synth["X"], synth["y"]
    with pytest.raises(ValueError):
        build_model("lightgbm").fit(X, y)


def test_ordcal_requires_validation(synth):
    X, y = synth["X"], synth["y"]
    with pytest.raises(ValueError):
        ORDCAL().fit(X, y)


def test_ordcal_trains_and_stops_early(synth):
    X, y = synth["X"], synth["y"]
    model = ORDCAL(hidden=8, batch_size=1024, lam=1.0, seed=0)
    model.fit(X.iloc[:3000], y[:3000], X.iloc[3000:], y[3000:])
    p = model.predict_proba(X.iloc[3000:])
    assert p.shape == (len(y) - 3000,)
    assert ((p >= 0) & (p <= 1)).all()
    assert 1 <= model.best_iteration <= 200
    assert len(model.history_) >= model.best_iteration
    assert {"train_bce", "penalty_mean", "penalty_std", "val_logloss"} <= set(
        model.history_[0]
    )


def test_ordcal_ablations_change_the_network(synth):
    X, y = synth["X"], synth["y"]
    full = ORDCAL(hidden=8, seed=0)
    nopairs = ORDCAL(hidden=8, seed=0, use_pairs=False)
    rank = ORDCAL(hidden=8, seed=0, encoding="rank")
    for model in (full, nopairs, rank):
        model.fit(X.iloc[:1500], y[:1500], X.iloc[1500:2000], y[1500:2000])
    assert nopairs.parameter_count() < full.parameter_count()
    assert rank.parameter_count() < full.parameter_count()


def test_ordcal_seed_reproducible(synth):
    X, y = synth["X"], synth["y"]
    args = (X.iloc[:1500], y[:1500], X.iloc[1500:2000], y[1500:2000])
    a = ORDCAL(hidden=8, seed=5).fit(*args).predict_proba(X.iloc[:50])
    b = ORDCAL(hidden=8, seed=5).fit(*args).predict_proba(X.iloc[:50])
    assert np.allclose(a, b)


@pytest.mark.parametrize("name", sorted(SEEDED))
def test_run_seed_reaches_the_library(name):
    model = build_model(name, seed=7)
    assert model.params[SEEDED[name]] == 7


def test_logreg_has_no_seed_argument():
    assert build_model("logreg", seed=7).params == {}


def test_catboost_writes_no_files(synth, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    X, y = synth["X"], synth["y"]
    build_model("catboost").fit(
        X.iloc[:1000], y[:1000], X.iloc[1000:2000], y[1000:2000]
    )
    assert not any(tmp_path.iterdir())
