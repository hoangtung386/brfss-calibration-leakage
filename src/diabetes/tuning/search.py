"""Candidate configurations: random draws or an explicit grid."""

from __future__ import annotations

import itertools
from collections.abc import Mapping
from typing import Any

import numpy as np


def sample_params(
    space: Mapping[str, Mapping[str, Any]], rng: np.random.Generator
) -> dict[str, Any]:
    """Draw one configuration from a search space.

    Each entry is ``{type: ..., ...}`` with type one of ``choice`` (values),
    ``uniform`` and ``loguniform`` (low, high), ``int`` and ``logint``
    (integer low, high; ``logint`` samples on a log scale).
    """
    out: dict[str, Any] = {}
    for name, spec in space.items():
        kind = spec["type"]
        if kind == "choice":
            out[name] = spec["values"][int(rng.integers(len(spec["values"])))]
        elif kind == "uniform":
            out[name] = float(rng.uniform(spec["low"], spec["high"]))
        elif kind == "loguniform":
            out[name] = float(
                np.exp(rng.uniform(np.log(spec["low"]), np.log(spec["high"])))
            )
        elif kind == "int":
            out[name] = int(rng.integers(spec["low"], spec["high"] + 1))
        elif kind == "logint":
            value = np.exp(
                rng.uniform(np.log(spec["low"]), np.log(spec["high"] + 1))
            )
            out[name] = int(min(np.floor(value), spec["high"]))
        else:
            raise ValueError(f"Unknown space type '{kind}' for {name}")
    return out


def candidate_configs(
    spec: Mapping[str, Any], n_iter: int, seed: int
) -> list[dict[str, Any]]:
    """Return the configurations one model is allowed to try.

    A model spec with a ``grid`` key uses every grid point (logistic
    regression). Otherwise ``n_iter`` configurations are drawn from
    ``space`` with a generator seeded by ``seed``.
    """
    if "grid" in spec:
        keys = list(spec["grid"])
        return [
            dict(zip(keys, values, strict=True))
            for values in itertools.product(*spec["grid"].values())
        ]
    rng = np.random.default_rng(seed)
    return [sample_params(spec["space"], rng) for _ in range(n_iter)]
