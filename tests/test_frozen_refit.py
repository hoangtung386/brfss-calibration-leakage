"""Frozen refit (protocol 5.4): one recorded config, guard before test."""

from pathlib import Path

import pytest

from diabetes.experiments.fold import fit_fold, fit_frozen
from diabetes.experiments.runner import verify_frozen
from diabetes.io import code_hash, sha256_file

ROOT = Path(__file__).resolve().parents[1]


def _args(synth, model_spec, n=1500):
    return (
        synth["X"].iloc[:n],
        synth["y"][:n],
        synth["groups"][:n],
        synth["labels"].iloc[:n].reset_index(drop=True),
        "logreg",
        model_spec("logreg"),
    )


def _record(fit):
    return {
        "params": fit.params,
        "state": fit.state,
        "candidate": fit.validation["candidate"],
        "test_rows_read": False,
        "code_sha256": code_hash(ROOT),
        "protocol_sha256": sha256_file(ROOT / "configs" / "protocol.yaml"),
        "source": "results/validation_only/logreg_s3_f0.json",
    }


def test_frozen_refit_uses_recorded_config(synth, protocol, model_spec):
    tuned = fit_fold(*_args(synth, model_spec), {}, protocol, 0)
    frozen = fit_frozen(
        *_args(synth, model_spec),
        protocol,
        0,
        record=_record(tuned),
    )
    assert frozen.params == tuned.params
    assert frozen.state == tuned.state
    assert frozen.validation["frozen"] is True
    assert frozen.search["selected"].all()


def test_frozen_state_is_not_rechosen(synth, protocol, model_spec):
    tuned = fit_fold(*_args(synth, model_spec), {}, protocol, 0)
    record = _record(tuned) | {"state": "raw"}
    frozen = fit_frozen(
        *_args(synth, model_spec),
        protocol,
        0,
        record=record,
    )
    assert frozen.state == "raw"


def test_verify_frozen_accepts_clean_record(synth, protocol, model_spec):
    tuned = fit_fold(*_args(synth, model_spec), {}, protocol, 0)
    verify_frozen(ROOT, _record(tuned), "logreg_s3_f0")


def test_verify_frozen_aborts_on_code_drift(synth, protocol, model_spec):
    tuned = fit_fold(*_args(synth, model_spec), {}, protocol, 0)
    record = _record(tuned) | {"code_sha256": "0" * 64}
    with pytest.raises(RuntimeError, match="source changed"):
        verify_frozen(ROOT, record, "logreg_s3_f0")


def test_verify_frozen_aborts_on_protocol_drift(synth, protocol, model_spec):
    tuned = fit_fold(*_args(synth, model_spec), {}, protocol, 0)
    record = _record(tuned) | {"protocol_sha256": "0" * 64}
    with pytest.raises(RuntimeError, match="protocol.yaml changed"):
        verify_frozen(ROOT, record, "logreg_s3_f0")


def test_verify_frozen_aborts_if_test_already_read(
    synth, protocol, model_spec
):
    tuned = fit_fold(*_args(synth, model_spec), {}, protocol, 0)
    record = _record(tuned) | {"test_rows_read": True}
    with pytest.raises(RuntimeError, match="test_rows_read"):
        verify_frozen(ROOT, record, "logreg_s3_f0")
