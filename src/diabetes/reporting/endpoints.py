"""Endpoints E1, E2 and E3 (protocol sec. 7.2 and 7.4).

E2 (primary): worst-group ECE of ORDCAL minus that of the comparator, on the
pooled out-of-fold (OOF) predictions of one seed. Passes when the 95% paired
bootstrap CI lies below zero, in every seed.

E1 (secondary): AUROC of ORDCAL minus AUROC of the reference model. Passes
when the lower CI bound exceeds the margin, in every seed.

E3 (report only): mean net benefit over the 10-20% threshold window.

The comparator for E2 is chosen from validation GECE only, before any test
result is read (protocol sec. 12, item 6).
"""

from __future__ import annotations

from functools import partial
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from diabetes.io import read_json, write_json
from diabetes.metrics.decision import net_benefit
from diabetes.metrics.discrimination import auroc
from diabetes.metrics.fairness import GroupEce
from diabetes.stats.bootstrap import bootstrap_ci


def choose_comparator(
    out_dir: Path, baselines: list[str], seed: int, n_folds: int
) -> dict[str, Any]:
    """Baseline with the lowest mean validation GECE over folds."""
    scores = {}
    for name in baselines:
        values = [
            read_json(out_dir / "selection" / f"{name}_s{seed}_f{fold}.json")[
                "validation"
            ]["gece"]
            for fold in range(n_folds)
        ]
        scores[name] = float(np.nanmean(values))
    best = min(
        scores, key=lambda k: np.inf if np.isnan(scores[k]) else scores[k]
    )
    record = {
        "seed": seed,
        "model": best,
        "validation_gece_mean": scores[best],
        "all": scores,
    }
    write_json(record, out_dir / "selection" / f"comparator_s{seed}.json")
    return record


def _oof(predictions: pd.DataFrame, model: str, seed: int) -> pd.DataFrame:
    """Selected-state predictions of one model, one row per dataset row."""
    part = predictions[
        (predictions["model"] == model)
        & (predictions["seed"] == seed)
        & predictions["selected"]
    ]
    return part.sort_values("id_row").reset_index(drop=True)


def mean_net_benefit(y, p, lo: float, hi: float) -> float:
    """Average net benefit over 11 thresholds spanning ``[lo, hi]``."""
    thresholds = np.linspace(lo, hi, 11)
    return float(np.mean([net_benefit(y, p, t) for t in thresholds]))


def e2_difference(gece, y, p_ord, p_comp, idx=None) -> float:
    """GECE(ORDCAL) minus GECE(comparator) on rows ``idx`` (all if None).

    ``gece`` takes the row index too, so group membership follows each row
    through a bootstrap resample.
    """
    return gece(y, p_ord, idx) - gece(y, p_comp, idx)


def e1_difference(y, p_ord, p_ref, idx=None) -> float:
    """AUROC(ORDCAL) minus AUROC(reference) on rows ``idx`` (all if None)."""
    rows = slice(None) if idx is None else idx
    return auroc(y[rows], p_ord[rows]) - auroc(y[rows], p_ref[rows])


def e3_difference(y, p_ord, p_ref, lo: float, hi: float, idx=None) -> float:
    """Mean net benefit difference over the threshold window."""
    rows = slice(None) if idx is None else idx
    return mean_net_benefit(y[rows], p_ord[rows], lo, hi) - mean_net_benefit(
        y[rows], p_ref[rows], lo, hi
    )


def evaluate_endpoints(
    predictions: pd.DataFrame,
    comparators: dict[int, str],
    reference: str,
    protocol: dict[str, Any],
) -> dict[str, Any]:
    """Compute E2, E1 and E3 for every seed, with the bootstrap CIs."""
    n_boot = protocol["bootstrap"]["n_boot"]
    alpha = protocol["bootstrap"]["alpha"]
    margin = protocol["endpoints"]["e1_margin"]
    low, high = protocol["endpoints"]["e3_thresholds"]
    factors = protocol["ece"]["factors"]
    min_rows = protocol["ece"]["min_class_rows"]
    n_bins = protocol["ece"]["n_bins"]
    report: dict[str, Any] = {"per_seed": {}}
    for seed, comparator in comparators.items():
        ord_ = _oof(predictions, "ordcal", seed)
        comp = _oof(predictions, comparator, seed)
        ref = _oof(predictions, reference, seed)
        if not (
            ord_["id_row"].equals(comp["id_row"])
            and ord_["id_row"].equals(ref["id_row"])
        ):
            raise ValueError("OOF rows differ between models")
        y = ord_["y"].to_numpy()
        p_ord = ord_["p"].to_numpy()
        p_comp = comp["p"].to_numpy()
        p_ref = ref["p"].to_numpy()
        gece = GroupEce(ord_[list(factors)], factors, y, min_rows, n_bins)
        n = len(y)

        e2 = bootstrap_ci(
            partial(e2_difference, gece, y, p_ord, p_comp),
            n,
            n_boot,
            alpha,
            seed,
        )
        e1 = bootstrap_ci(
            partial(e1_difference, y, p_ord, p_ref), n, n_boot, alpha, seed
        )
        e3 = bootstrap_ci(
            partial(e3_difference, y, p_ord, p_ref, low, high),
            n,
            n_boot,
            alpha,
            seed,
        )
        report["per_seed"][seed] = {
            "comparator": comparator,
            "gece_ordcal": gece(y, p_ord),
            "gece_comparator": gece(y, p_comp),
            "E2": {
                "diff": e2[0],
                "low": e2[1],
                "high": e2[2],
                "pass": bool(e2[2] < 0),
            },
            "E1": {
                "diff": e1[0],
                "low": e1[1],
                "high": e1[2],
                "pass": bool(e1[1] > margin),
            },
            "E3": {
                "diff": e3[0],
                "low": e3[1],
                "high": e3[2],
                "pass": bool(e3[1] > 0),
                "report_only": True,
            },
        }
    seeds = report["per_seed"].values()
    report["E2_pass_all_seeds"] = all(s["E2"]["pass"] for s in seeds)
    report["E1_pass_all_seeds"] = all(s["E1"]["pass"] for s in seeds)
    return report
