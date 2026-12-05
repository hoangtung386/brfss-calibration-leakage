"""Structured versions of the manuscript tables for the DOCX build.

The values come from results/tables/*.csv and results/selection_used/*.json
through the same helpers that scripts/make_latex_tables.py uses (fmt,
read_csv, selected_states, half_sample_summary, mean_auprc). No number is
typed by hand. scripts/make_docx.py compares every numeric token of these
tables with the LaTeX tables in paper/tex/tables/ and fails on any mismatch.

Each table is a dict with:
  label    LaTeX label, e.g. "tab:endpoints"
  caption  caption source text (LaTeX markup, same as the .tex table)
  align    one letter per column, "l" or "r"
  rows     list of (kind, cells) or (kind, cells, align); kind is
           "header", "body", "panel" or "gap"; align overrides the table
           alignment for that row (panel (a) of the endpoints table)
  note     optional note printed under the table (LaTeX markup) or ""
  size     font size in points for the cells
"""

from __future__ import annotations

import make_latex_tables as mlt

MINUS = "\u2212"


def num(value: str, places: int, sign: bool = False) -> str:
    """mlt.fmt with the LaTeX minus replaced by a Unicode minus."""
    return mlt.fmt(value, places, sign=sign).replace("$-$", MINUS)


def _table(label, caption, align, rows, note="", size=9.0):
    return {
        "label": label,
        "caption": caption,
        "align": align,
        "rows": rows,
        "note": note,
        "size": size,
    }


def table_leakage() -> dict:
    rows = [("header", ["Dedup", "Split", "Test rows", "AUROC"])]
    for r in mlt.read_csv("leakage_audit.csv"):
        rows.append(
            (
                "body",
                [
                    r["dedup"],
                    r["split"],
                    f"{int(r['n_test']):,}",
                    num(r["auroc"], 5),
                ],
            )
        )
    return _table(
        "tab:leakage",
        "Exact deduplication and split rule, AUROC of one LightGBM model "
        "(seed 0, first outer fold).",
        "llrr",
        rows,
    )


def table_calibration() -> dict:
    by_key = {
        (r["model"], r["state"]): r
        for r in mlt.read_csv("paper_calibration_states.csv")
    }
    order = [(m, s) for m in mlt.BASELINES for s in mlt.STATE_ORDER]
    order.append(("ordcal", "raw"))
    rows = [
        (
            "header",
            [
                "Model",
                "State",
                "AUROC in",
                "AUROC cf",
                "AUROC test",
                f"in {MINUS} raw",
                f"cf {MINUS} raw",
                f"in {MINUS} cf",
            ],
        )
    ]
    prev = None
    for key in order:
        if prev is not None and key[0] != prev:
            rows.append(("gap", []))
        prev = key[0]
        r = by_key[key]
        raw = key[1] == "raw"
        rows.append(
            (
                "body",
                [
                    mlt.MODEL_LABEL[key[0]],
                    key[1],
                    num(r["in_auroc"], 5),
                    num(r["cf_auroc"], 5),
                    num(r["test_auroc"], 5),
                    "0" if raw else num(r["in_minus_raw"], 5, sign=True),
                    "0" if raw else num(r["cf_minus_raw"], 5, sign=True),
                    "0" if raw else num(r["in_minus_cf"], 5, sign=True),
                ],
            )
        )
    return _table(
        "tab:calibration",
        "Calibration inflation: AUROC of each calibration state when the "
        "calibrator is scored on the rows it was fitted to (in), on "
        "validation rows after two-way cross-fitting (cf), and on "
        "the held-out "
        "fold (test). Means over 15 outer fits.",
        "llrrrrrr",
        rows,
        size=8.0,
    )


def table_half(summary: dict) -> dict:
    rows = [
        (
            "header",
            [
                "Model",
                "AUROC raw (same half)",
                "Gain at half size",
                "ECE at half size",
            ],
        )
    ]
    for m in mlt.BASELINES:
        s = summary[m]
        rows.append(
            (
                "body",
                [
                    mlt.MODEL_LABEL[m],
                    f"{s['rawA']:.5f}",
                    f"{s['gain']:.5f}",
                    f"{s['half_ece']:.5f}",
                ],
            )
        )
    return _table(
        "tab:half",
        "Half-sample control. A calibrator (isotonic per cell) fitted "
        "on half of "
        "the validation rows and scored on that same half. Means "
        "over 15 outer fits.",
        "lrrr",
        rows,
        note="Means over 15 outer fits, four baselines.",
    )


def table_ranking() -> dict:
    by_model = {r["model"]: r for r in mlt.read_csv("paper_ranking.csv")}
    brier_sd = {
        r["model"]: r["brier_std"] for r in mlt.read_csv("fold_summary.csv")
    }
    auprc = mlt.mean_auprc()
    order = sorted(
        mlt.MODEL_ORDER,
        key=lambda m: -float(by_model[m]["validation_auroc_in_sample"]),
    )
    rows = [
        (
            "header",
            [
                "Model",
                "State",
                "AUROC validation",
                "AUROC test",
                "Brier test (SD)",
                "Sens@80 test",
                "AUPRC",
            ],
        )
    ]
    for m in order:
        r = by_model[m]
        rows.append(
            (
                "body",
                [
                    mlt.MODEL_LABEL[m],
                    "raw" if m == "ordcal" else "isotonic_cell",
                    num(r["validation_auroc_in_sample"], 5),
                    num(r["test_auroc"], 5),
                    f"{num(r['brier_mean'], 5)} ({num(brier_sd[m], 5)})",
                    num(r["sens80_sensitivity_mean"], 5),
                    num(f"{auprc[m]:.10f}", 4),
                ],
            )
        )
    return _table(
        "tab:ranking",
        "Ranking by validation AUROC, with held-out results. Baseline "
        "validation "
        "AUROC is in-sample for the calibrator. Sorted by validation AUROC.",
        "llrrrrr",
        rows,
        note="AUROC, Brier and Sens@80 on test are means over 15 outer "
        "fits; the Brier SD is across folds. AUPRC is computed on pooled "
        "out-of-fold predictions and averaged over three seeds.",
        size=8.5,
    )


def table_endpoints() -> dict:
    by_seed = {r["seed"]: r for r in mlt.read_csv("paper_endpoints.csv")}
    seeds = sorted(by_seed)
    label = {
        "xgboost": "XGBoost",
        "catboost": "CatBoost",
        "logreg": "Logistic reg.",
    }

    def cell(r: dict, name: str) -> str:
        diff = num(r[f"{name}_diff"], 5, sign=True)
        lo = num(r[f"{name}_low"], 5, sign=True)
        hi = num(r[f"{name}_high"], 5, sign=True)
        return f"{diff} [{lo}, {hi}]"

    rows = [
        ("panel", ["(a)"]),
        (
            "header",
            ["Seed", "E2 comparator", "GECE ORDCAL", "GECE comparator"],
            "llrr",
        ),
    ]
    for s in seeds:
        r = by_seed[s]
        rows.append(
            (
                "body",
                [
                    s,
                    label[r["comparator"]],
                    num(r["gece_ordcal"], 5),
                    num(r["gece_comparator"], 5),
                ],
                "llrr",
            )
        )
    rows.append(("panel", ["(b)"]))
    rows.append(("header", ["Endpoint"] + [f"Seed {s}" for s in seeds]))
    for name in ("E1", "E2", "E3"):
        rows.append(
            (
                "body",
                [f"{name} diff [95% CI]"]
                + [cell(by_seed[s], name) for s in seeds],
            )
        )
    return _table(
        "tab:endpoints",
        "Endpoints by seed. Differences are ORDCAL minus the "
        "comparator (E2) or minus LightGBM (E1, E3). Intervals are 95\\% "
        "person-level bootstrap intervals with 2,000 resamples.",
        "lrrr",
        rows,
        size=8.0,
    )


def table_b2(selected: dict) -> dict:
    by_key = {
        (r["model"], r["state"]): r
        for r in mlt.read_csv("paper_b2_states.csv")
    }
    rows = [
        (
            "header",
            ["Model", "State", "GECE (mean of 3 seeds)", "ECE overall (mean)"],
        )
    ]
    prev = None
    for m in mlt.MODEL_ORDER:
        if prev is not None:
            rows.append(("gap", []))
        prev = m
        for state in mlt.STATE_ORDER:
            if (m, state) not in by_key:
                continue
            r = by_key[(m, state)]
            mark = " (selected)" if state in selected[m] else ""
            rows.append(
                (
                    "body",
                    [
                        mlt.MODEL_LABEL[m],
                        f"{state}{mark}",
                        num(r["gece_mean"], 5),
                        num(r["ece_overall_mean"], 5),
                    ],
                )
            )
    return _table(
        "tab:b2",
        "Endpoint B2: held-out GECE of every calibration state, "
        "with ORDCAL raw. "
        "Pooled out-of-fold test predictions, mean over three seeds.",
        "llrr",
        rows,
    )


def table_subgroups() -> dict:
    lookup = {
        (r["model"], r["group"]): r["slope"]
        for r in mlt.read_csv("paper_subgroups.csv")
        if r["factor"] == "age_group"
    }
    groups = ["18-34", "35-44", "45-59", "60-69", "70+"]
    labels = [mlt.MODEL_LABEL[m] for m in mlt.MODEL_ORDER]
    rows = [("header", ["Age"] + labels)]
    for g in groups:
        rows.append(
            ("body", [g] + [num(lookup[(m, g)], 3) for m in mlt.MODEL_ORDER])
        )
    return _table(
        "tab:subgroups",
        "Calibration slope by age band for each model's selected "
        "state. A slope of "
        "1 is ideal. Pooled out-of-fold rows, mean over three seeds.",
        "lrrrrr",
        rows,
    )


def table_subgroups_socio() -> dict:
    lookup = {
        (r["model"], r["group"]): r
        for r in mlt.read_csv("paper_subgroups.csv")
    }
    spec = [
        ("low", "Income: low"),
        ("middle", "Income: middle"),
        ("high", "Income: high"),
        ("no_college", "Education: no college"),
        ("some_college", "Education: some college"),
        ("college_grad", "Education: college graduate"),
    ]
    rows = [
        (
            "header",
            ["Subgroup", "n per seed", "Positives per seed"]
            + [mlt.MODEL_LABEL[m] for m in mlt.MODEL_ORDER],
        )
    ]
    for group, text in spec:
        first = lookup[("catboost", group)]
        cells = [text, f"{int(first['n']):,}", f"{int(first['n_pos']):,}"]
        for m in mlt.MODEL_ORDER:
            r = lookup[(m, group)]
            # Slope and its SD on two lines, as in the LaTeX table.
            cells.append(f"{num(r['slope'], 3)}\n({num(r['slope_sd'], 3)})")
        rows.append(("body", cells))
    return _table(
        "tab:subgroups_socio",
        "Calibration slope by income and education for each model's "
        "selected state. Slope with SD over three seeds in parentheses. "
        "Pooled out-of-fold rows; n and positives are per seed. A slope "
        "of 1 is ideal.",
        "lrrrrrrr",
        rows,
        size=8.0,
    )


# Map from the \input{tables/<name>} file name to the builder.
def build_all() -> dict[str, dict]:
    selected = mlt.selected_states()
    summary = mlt.half_sample_summary()
    mlt.checks(summary, selected)
    return {
        "leakage": table_leakage(),
        "calibration": table_calibration(),
        "half": table_half(summary),
        "ranking": table_ranking(),
        "endpoints": table_endpoints(),
        "b2": table_b2(selected),
        "subgroups": table_subgroups(),
        "subgroups_socio": table_subgroups_socio(),
    }
