"""Generate the LaTeX tables for the manuscript from the committed CSV outputs.

Reads results/tables/*.csv and results/selection_used/*.json and writes
paper/tex/tables/*.tex. No number is typed by hand. Values keep the digits
the CSV already has: a value is padded with zeros to the table precision, and
rounded only if the CSV has more digits than the table shows.

The script also checks that the half-sample means match the figures quoted in
the text of Section 4.2, and that the selected calibration state of every
baseline is the one written in Section 4.4.1.
"""

from __future__ import annotations

import argparse
import csv
import json
from collections import Counter
from decimal import ROUND_HALF_EVEN, Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TABLES = ROOT / "results" / "tables"
SELECTION_USED = ROOT / "results" / "selection_used"
OUT = ROOT / "paper" / "tex" / "tables"

MODEL_ORDER = ["catboost", "lightgbm", "xgboost", "logreg", "ordcal"]
MODEL_LABEL = {
    "catboost": "CatBoost",
    "lightgbm": "LightGBM",
    "xgboost": "XGBoost",
    "logreg": "Logistic reg.",
    "ordcal": "ORDCAL",
}
STATE_ORDER = ["isotonic_cell", "isotonic_global", "raw"]
BASELINES = ["catboost", "lightgbm", "xgboost", "logreg"]


def fmt(value: str, places: int, sign: bool = False) -> str:
    """Format a CSV string to `places` decimals without adding rounding."""
    d = Decimal(value)
    q = d.quantize(Decimal(1).scaleb(-places), rounding=ROUND_HALF_EVEN)
    if q == 0:
        text = f"{0:.{places}f}"
    else:
        text = f"{q:.{places}f}"
    if sign and q > 0:
        return "+" + text
    if sign and q < 0:
        return "$-$" + text[1:]
    return text


def read_csv(name: str) -> list[dict[str, str]]:
    with open(TABLES / name, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def write(name: str, body: str) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / name).write_text(body, encoding="utf-8")


def wrap(
    label: str,
    caption: str,
    colspec: str,
    rows: list[str],
    note: str,
    fit_width: bool = False,
    size: str = "\\small",
    tabcolsep: str = "",
) -> str:
    """Return a booktabs table. fit_width scales a wide table to the text.

    size sets the font size inside the table. tabcolsep, when given, sets the
    column separation (for example "3.5pt") before the tabular starts.
    """
    header_and_rows = "\n".join(rows)
    tabular = (
        f"\\begin{{tabular}}{{{colspec}}}\n"
        "\\toprule\n"
        f"{header_and_rows}\n"
        "\\bottomrule\n"
        "\\end{tabular}\n"
    )
    if fit_width:
        tabular = "\\resizebox{\\linewidth}{!}{%\n" + tabular + "}\n"
    footer = (
        f"\\par\\smallskip{{\\footnotesize\\centering {note}\\par}}\n"
        if note
        else ""
    )
    return (
        "\\begin{table}[htbp]\n"
        "\\centering\n"
        f"{size}\n"
        + (f"\\setlength{{\\tabcolsep}}{{{tabcolsep}}}\n" if tabcolsep else "")
        + f"\\caption{{{caption}}}\n"
        f"\\label{{{label}}}\n"
        f"{tabular}"
        f"{footer}"
        "\\end{table}\n"
    )


def selected_states() -> dict[str, set[str]]:
    seen: dict[str, Counter] = {}
    for path in SELECTION_USED.glob("*.json"):
        rec = json.loads(path.read_text(encoding="utf-8"))
        seen.setdefault(rec["model"], Counter())[rec["state"]] += 1
    return {m: set(c) for m, c in seen.items()}


def table_leakage() -> str:
    rows = read_csv("leakage_audit.csv")
    lines = ["Dedup & Split & Test rows & AUROC \\\\", "\\midrule"]
    for r in rows:
        lines.append(
            f"{r['dedup']} & {r['split']} & {int(r['n_test']):,} & "
            f"{fmt(r['auroc'], 5)} \\\\"
        )
    return wrap(
        "tab:leakage",
        "Exact deduplication and split rule, AUROC of one LightGBM model "
        "(seed 0, first outer fold).",
        "llrr",
        lines,
        "",
    )


def table_calibration() -> str:
    rows = read_csv("paper_calibration_states.csv")
    by_key = {(r["model"], r["state"]): r for r in rows}
    order = [
        ("catboost", "isotonic_cell"),
        ("catboost", "isotonic_global"),
        ("catboost", "raw"),
        ("lightgbm", "isotonic_cell"),
        ("lightgbm", "isotonic_global"),
        ("lightgbm", "raw"),
        ("xgboost", "isotonic_cell"),
        ("xgboost", "isotonic_global"),
        ("xgboost", "raw"),
        ("logreg", "isotonic_cell"),
        ("logreg", "isotonic_global"),
        ("logreg", "raw"),
        ("ordcal", "raw"),
    ]
    lines = [
        "Model & State & AUROC in & AUROC cf & AUROC test & in $-$ "
        "raw & cf $-$ raw & in $-$ cf \\\\",
        "\\midrule",
    ]
    prev = None
    for key in order:
        r = by_key[key]
        if prev is not None and key[0] != prev:
            lines.append("\\addlinespace")
        prev = key[0]
        raw_state = key[1] == "raw"
        lines.append(
            f"{MODEL_LABEL[key[0]]} & {key[1].replace('_', chr(92) + '_')} & "
            f"{fmt(r['in_auroc'], 5)} & {fmt(r['cf_auroc'], 5)} & "
            f"{fmt(r['test_auroc'], 5)} & "
            f"{'0' if raw_state else fmt(r['in_minus_raw'], 5, sign=True)} & "
            f"{'0' if raw_state else fmt(r['cf_minus_raw'], 5, sign=True)} & "
            f"{'0' if raw_state else fmt(r['in_minus_cf'], 5, sign=True)} \\\\"
        )
    return wrap(
        "tab:calibration",
        "Calibration inflation: AUROC of each calibration state when the "
        "calibrator is scored on the rows it was fitted to (in), on "
        "validation rows after two-way cross-fitting (cf), and on "
        "the held-out "
        "fold (test). Means over 15 outer fits.",
        "llrrrrrr",
        lines,
        "",
        size="\\footnotesize",
        tabcolsep="3.5pt",
    )


def half_sample_summary() -> dict[str, dict[str, float]]:
    rows = read_csv("calibration_half.csv")
    out: dict[str, dict[str, float]] = {}
    for model in BASELINES:
        part = [
            r
            for r in rows
            if r["model"] == model and r["state"] == "isotonic_cell"
        ]
        n = len(part)
        raw = sum(float(r["rawA_auroc"]) for r in part) / n
        half = sum(float(r["half_auroc"]) for r in part) / n
        half_ece = sum(float(r["half_ece"]) for r in part) / n
        out[model] = {
            "rawA": raw,
            "gain": half - raw,
            "half_ece": half_ece,
            "n": n,
        }
    return out


def table_half(summary: dict[str, dict[str, float]]) -> str:
    lines = [
        "Model & AUROC raw (same half) & Gain at half size & ECE "
        "at half size \\\\",
        "\\midrule",
    ]
    for model in BASELINES:
        s = summary[model]
        lines.append(
            f"{MODEL_LABEL[model]} & {s['rawA']:.5f} & {s['gain']:.5f} "
            f"& {s['half_ece']:.5f} \\\\"
        )
    return wrap(
        "tab:half",
        "Half-sample control. A calibrator (isotonic per cell) fitted "
        "on half of "
        "the validation rows and scored on that same half. Means "
        "over 15 outer fits.",
        "lrrr",
        lines,
        "Means over 15 outer fits, four baselines.",
    )


def mean_auprc() -> dict[str, float]:
    """Pooled out-of-fold AUPRC of the selected state, mean over seeds."""
    part: dict[str, list[float]] = {}
    for r in read_csv("oof_summary.csv"):
        if r["selected"] == "True":
            part.setdefault(r["model"], []).append(float(r["auprc"]))
    return {m: sum(v) / len(v) for m, v in part.items()}


def table_ranking() -> str:
    rows = read_csv("paper_ranking.csv")
    by_model = {r["model"]: r for r in rows}
    brier_sd = {
        r["model"]: r["brier_std"] for r in read_csv("fold_summary.csv")
    }
    auprc = mean_auprc()
    order = sorted(
        MODEL_ORDER,
        key=lambda m: -float(by_model[m]["validation_auroc_in_sample"]),
    )
    lines = [
        "Model & State & AUROC validation & AUROC test & Brier test (SD) "
        "& Sens@80 test & AUPRC \\\\",
        "\\midrule",
    ]
    for m in order:
        r = by_model[m]
        state = "raw" if m == "ordcal" else "isotonic\\_cell"
        lines.append(
            f"{MODEL_LABEL[m]} & {state} & "
            f"{fmt(r['validation_auroc_in_sample'], 5)} & "
            f"{fmt(r['test_auroc'], 5)} & "
            f"{fmt(r['brier_mean'], 5)} ({fmt(brier_sd[m], 5)}) & "
            f"{fmt(r['sens80_sensitivity_mean'], 5)} & "
            f"{fmt(f'{auprc[m]:.10f}', 4)} \\\\"
        )
    return wrap(
        "tab:ranking",
        "Ranking by validation AUROC, with held-out results. Baseline "
        "validation "
        "AUROC is in-sample for the calibrator. Sorted by validation AUROC.",
        "llrrrrr",
        lines,
        "AUROC, Brier and Sens@80 on test are means over 15 outer fits; "
        "the Brier SD is across folds. AUPRC (area under the "
        "precision--recall curve) is computed on pooled out-of-fold "
        "predictions and averaged over three seeds.",
        fit_width=True,
    )



def table_endpoints() -> str:
    rows = {r["seed"]: r for r in read_csv("paper_endpoints.csv")}
    seeds = sorted(rows)
    label = {
        "xgboost": "XGBoost",
        "catboost": "CatBoost",
        "logreg": "Logistic reg.",
    }

    def cell(r: dict[str, str], name: str) -> str:
        diff = fmt(r[f"{name}_diff"], 5, sign=True)
        lo = fmt(r[f"{name}_low"], 5, sign=True)
        hi = fmt(r[f"{name}_high"], 5, sign=True)
        return f"{diff} [{lo}, {hi}]"

    panel_a = [
        "Seed & E2 comparator & GECE ORDCAL & GECE comparator \\\\",
        "\\midrule",
    ]
    for s in seeds:
        r = rows[s]
        panel_a.append(
            f"{s} & {label[r['comparator']]} & "
            f"{fmt(r['gece_ordcal'], 5)} & {fmt(r['gece_comparator'], 5)} \\\\"
        )
    panel_b = [
        "Endpoint & " + " & ".join(f"Seed {s}" for s in seeds) + " \\\\",
        "\\midrule",
    ]
    for name in ("E1", "E2", "E3"):
        cells = " & ".join(cell(rows[s], name) for s in seeds)
        panel_b.append(f"{name} diff [95\\% CI] & {cells} \\\\")

    def tabular(colspec: str, lines: list[str]) -> str:
        return (
            f"\\begin{{tabular}}{{{colspec}}}\n\\toprule\n"
            + "\n".join(lines)
            + "\n\\bottomrule\n\\end{tabular}\n"
        )

    return (
        "\\begin{table}[htbp]\n"
        "\\centering\n"
        "\\small\n"
        "\\caption{Endpoints by seed. Differences are ORDCAL minus the "
        "comparator (E2) or minus LightGBM (E1, E3). Intervals are 95\\% "
        "person-level bootstrap intervals with 2,000 resamples.}\n"
        "\\label{tab:endpoints}\n"
        "\\textbf{(a)}\\par\\smallskip\n"
        + tabular("llrr", panel_a)
        + "\\par\\smallskip\n"
        "\\textbf{(b)}\\par\\smallskip\n"
        "{\\scriptsize\\setlength{\\tabcolsep}{4pt}\n"
        + tabular("lrrr", panel_b)
        + "}\n"
        "\\end{table}\n"
    )

def table_b2(selected: dict[str, set[str]]) -> str:
    rows = read_csv("paper_b2_states.csv")
    by_key = {(r["model"], r["state"]): r for r in rows}
    lines = [
        "Model & State & GECE (mean of 3 seeds) & ECE overall (mean) \\\\",
        "\\midrule",
    ]
    prev = None
    for m in MODEL_ORDER:
        if prev is not None:
            lines.append("\\addlinespace")
        prev = m
        for state in STATE_ORDER:
            if (m, state) not in by_key:
                continue
            r = by_key[(m, state)]
            mark = " (selected)" if state in selected[m] else ""
            st = state.replace("_", "\\_")
            lines.append(
                f"{MODEL_LABEL[m]} & {st}{mark} & {fmt(r['gece_mean'], 5)} & "
                f"{fmt(r['ece_overall_mean'], 5)} \\\\"
            )
    return wrap(
        "tab:b2",
        "Endpoint B2: held-out GECE of every calibration state, "
        "with ORDCAL raw. "
        "Pooled out-of-fold test predictions, mean over three seeds.",
        "llrr",
        lines,
        "",
    )


def table_subgroups() -> str:
    rows = [
        r
        for r in read_csv("paper_subgroups.csv")
        if r["factor"] == "age_group"
    ]
    groups = ["18-34", "35-44", "45-59", "60-69", "70+"]
    lookup = {(r["model"], r["group"]): r["slope"] for r in rows}
    lines = [
        "Age & " + " & ".join(MODEL_LABEL[m] for m in MODEL_ORDER) + " \\\\",
        "\\midrule",
    ]
    for g in groups:
        cells = [fmt(lookup[(m, g)], 3) for m in MODEL_ORDER]
        lines.append(f"{g} & " + " & ".join(cells) + " \\\\")
    return wrap(
        "tab:subgroups",
        "Calibration slope by age band for each model's selected "
        "state. A slope of "
        "1 is ideal. Pooled out-of-fold rows, mean over three seeds.",
        "lrrrrr",
        lines,
        "",
    )


def table_subgroups_socio() -> str:
    rows = read_csv("paper_subgroups.csv")
    lookup = {(r["model"], r["group"]): r for r in rows}
    spec = [
        ("low", "Income: low"),
        ("middle", "Income: middle"),
        ("high", "Income: high"),
        ("no_college", "Education: no college"),
        ("some_college", "Education: some college"),
        ("college_grad", "Education: college graduate"),
    ]
    lines = [
        "Subgroup & n per seed & Positives per seed & "
        + " & ".join(MODEL_LABEL[m] for m in MODEL_ORDER)
        + " \\\\",
        "\\midrule",
    ]
    for group, label in spec:
        first = lookup[("catboost", group)]
        cells = []
        for m in MODEL_ORDER:
            r = lookup[(m, group)]
            # Slope and its SD on two lines so each model fits its column.
            cells.append(
                f"{fmt(r['slope'], 3)} \\\\ ({fmt(r['slope_sd'], 3)})"
            )
        lines.append(
            f"{label} & {int(first['n']):,} & {int(first['n_pos']):,} & "
            + " & ".join(
                f"\\begin{{tabular}}[t]{{@{{}}l@{{}}}}{c}\\end{{tabular}}"
                for c in cells
            )
            + " \\\\"
        )
    return wrap(
        "tab:subgroups_socio",
        "Calibration slope by income and education for each model's "
        "selected state. Slope with SD over three seeds in parentheses. "
        "Pooled out-of-fold rows; n and positives are per seed. A slope "
        "of 1 is ideal.",
        "lrrrrrrr",
        lines,
        "",
        size="\\footnotesize",
        tabcolsep="2pt",
    )


def checks(
    summary: dict[str, dict[str, float]], selected: dict[str, set[str]]
) -> None:
    # Section 4.4.1 says the selected state of each baseline is isotonic_cell.
    for m in BASELINES:
        assert selected[m] == {"isotonic_cell"}, (m, selected[m])
    assert selected["ordcal"] == {"raw"}, selected["ordcal"]
    # Section 4.2 quotes these half-sample gains (rounded to 4 decimals).
    expected = {
        "catboost": "0.0137",
        "lightgbm": "0.0137",
        "logreg": "0.0153",
        "xgboost": "0.0139",
    }
    for m, text in expected.items():
        got = f"{summary[m]['gain']:.4f}"
        assert got == text, (m, got, text)
    # Each table has the row count the text relies on.
    assert len(read_csv("leakage_audit.csv")) == 4
    assert len(read_csv("paper_endpoints.csv")) == 3
    assert len(read_csv("paper_b2_states.csv")) == 13


def main() -> None:
    argparse.ArgumentParser(description=__doc__).parse_args()
    selected = selected_states()
    summary = half_sample_summary()
    checks(summary, selected)
    write("leakage.tex", table_leakage())
    write("calibration.tex", table_calibration())
    write("half.tex", table_half(summary))
    write("ranking.tex", table_ranking())
    write("endpoints.tex", table_endpoints())
    write("b2.tex", table_b2(selected))
    write("subgroups.tex", table_subgroups())
    write("subgroups_socio.tex", table_subgroups_socio())
    print(sorted(p.name for p in OUT.glob("*.tex")))


if __name__ == "__main__":
    main()
