"""Paper figures drawn from results/tables and results/predictions only.

Written to results/figures/:
  leakage_audit.png       four dedup x split AUROCs
                          (tables/leakage_audit.csv)
  calibration_states.png  in / half / cf / test AUROC per state
                          (tables/calibration_*.csv)
  reliability_age.png     reliability of the selected state by age
                          group (predictions/)
"""

import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from PIL import Image  # noqa: E402

from _common import ROOT  # noqa: E402
from diabetes.calibration import STATES  # noqa: E402
from diabetes.io import read_results  # noqa: E402

BASELINES = ("logreg", "lightgbm", "xgboost", "catboost")
MODEL_ORDER = ("catboost", "lightgbm", "xgboost", "logreg", "ordcal")
MODEL_LABEL = {
    "catboost": "CatBoost",
    "lightgbm": "LightGBM",
    "xgboost": "XGBoost",
    "logreg": "Logistic reg.",
    "ordcal": "ORDCAL",
}
AGES = ("18-34", "35-44", "45-59", "60-69", "70+")
BAR_COLORS = {
    "in": "#c44e52",
    "half": "#dd8452",
    "cf": "#55a868",
    "test": "#4c72b0",
}


def _save(fig, path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(path, dpi=300)
    plt.close(fig)
    with Image.open(path) as image:
        image.convert("RGB").save(path)
    return path


def leakage_figure(tables: Path, path: Path) -> Path:
    t = pd.read_csv(tables / "leakage_audit.csv")
    order = [
        "none-random",
        "none-signature",
        "exact-random",
        "exact-signature",
    ]
    t["key"] = t["dedup"] + "-" + t["split"]
    t = t.set_index("key").loc[order].reset_index()
    labels = [
        f"{'dedup' if d == 'exact' else 'no dedup'} / {s}"
        for d, s in zip(t["dedup"], t["split"], strict=True)
    ]
    colors = ["#c44e52" if d == "none" else "#4c72b0" for d in t["dedup"]]
    fig, ax = plt.subplots(figsize=(5.4, 3.8))
    ax.bar(range(len(t)), t["auroc"], color=colors)
    for i, v in enumerate(t["auroc"]):
        ax.text(i, v + 0.0003, f"{v:.4f}", ha="center", fontsize=7)
    ax.set_xticks(range(len(t)))
    ax.set_xticklabels(labels, fontsize=7)
    ax.tick_params(axis="y", labelsize=7)
    ax.set_ylim(0.81, 0.8315)
    ax.set_ylabel("AUROC", fontsize=8)
    return _save(fig, path)


def calibration_states_figure(tables: Path, path: Path) -> Path:
    inflation = pd.read_csv(tables / "calibration_inflation.csv")
    half = pd.read_csv(tables / "calibration_half.csv")
    keys = ["model", "seed", "fold", "state"]
    m = inflation.merge(
        half[keys + ["half_auroc"]], on=keys, how="inner", validate="1:1"
    )
    m = m[m["model"].isin(BASELINES)]
    series = {
        "in": "in_auroc",
        "half": "half_auroc",
        "cf": "cf_auroc",
        "test": "test_auroc",
    }
    fig, axes = plt.subplots(1, len(STATES), figsize=(13, 4.2), sharey=True)
    width = 0.2
    x = np.arange(len(BASELINES))
    for ax, state in zip(axes, STATES, strict=True):
        part = (
            m[m["state"] == state]
            .groupby("model")[list(series.values())]
            .mean()
        )
        part = part.loc[list(BASELINES)]
        for i, (name, col) in enumerate(series.items()):
            ax.bar(
                x + (i - 1.5) * width,
                part[col],
                width,
                color=BAR_COLORS[name],
                label=name,
            )
        ax.set_xticks(x)
        ax.set_xticklabels(BASELINES, fontsize=9)
        ax.set_title(state)
        ax.set_ylim(0.78, 0.84)
    axes[0].set_ylabel("Mean AUROC over 15 outer fits")
    axes[-1].legend(title="scored on", fontsize=8)
    fig.suptitle(
        "In-sample scores rise when the calibrator sees the rows it scores "
        "(y axis starts at 0.78)",
        fontsize=10,
    )
    return _save(fig, path)


def reliability_age_figure(
    results: Path, path: Path, n_bins: int = 10, min_rows: int = 50
) -> Path:
    predictions = read_results(results / "predictions", "*.parquet")
    sel = predictions[predictions["selected"]]
    # Two rows (3 + 2) so each panel is large enough to read at print size.
    fig, axes_grid = plt.subplots(
        2, 3, figsize=(7.2, 5.0), sharex=True, sharey=True
    )
    axes = axes_grid.ravel()
    for ax, age in zip(axes[: len(AGES)], AGES, strict=True):
        part_age = sel[sel["age_group"] == age]
        n_pos = part_age.loc[part_age["model"] == "logreg", "y"].sum() / 3
        ax.plot([0, 1], [0, 1], "k--", linewidth=1)
        for model, part in part_age.groupby("model"):
            bins = np.clip((part["p"] * n_bins).astype(int), 0, n_bins - 1)
            agg = part.groupby(bins).agg(
                p=("p", "mean"), y=("y", "mean"), n=("y", "size")
            )
            agg = agg[agg["n"] >= min_rows]
            ax.plot(
                agg["p"], agg["y"], marker="o", markersize=2.5, label=model
            )
        ax.set_title(
            f"age {age} (~{int(n_pos)} positives per seed)", fontsize=7
        )
        ax.tick_params(labelsize=6)
    for ax in axes[len(AGES):]:
        ax.set_visible(False)
    for ax in axes_grid[:, 0]:
        ax.set_ylabel("Observed rate", fontsize=7)
    for ax in axes_grid[-1, :]:
        ax.set_xlabel("Predicted probability", fontsize=7)
    # Legend sits in the empty sixth cell.
    handles, labels = axes[0].get_legend_handles_labels()
    axes[len(AGES)].set_visible(True)
    axes[len(AGES)].axis("off")
    axes[len(AGES)].legend(handles, labels, fontsize=7, loc="center")
    return _save(fig, path)


def subgroup_slopes_figure(tables: Path, path: Path) -> Path:
    s = pd.read_csv(tables / "paper_subgroups.csv")
    spec = [
        ("age_group", "18-34", "Age 18-34"),
        ("age_group", "35-44", "Age 35-44"),
        ("age_group", "45-59", "Age 45-59"),
        ("age_group", "60-69", "Age 60-69"),
        ("age_group", "70+", "Age 70+"),
        ("income_group", "low", "Income low"),
        ("income_group", "middle", "Income middle"),
        ("income_group", "high", "Income high"),
        ("education_group", "no_college", "Education no college"),
        ("education_group", "some_college", "Education some college"),
        ("education_group", "college_grad", "Education college grad"),
        ("sex_group", "female", "Sex female"),
        ("sex_group", "male", "Sex male"),
    ]
    colors = {
        "catboost": "#4c72b0",
        "lightgbm": "#dd8452",
        "xgboost": "#55a868",
        "logreg": "#8172b3",
        "ordcal": "#c44e52",
    }
    fig, ax = plt.subplots(figsize=(6.4, 4.8))
    offsets = dict(zip(MODEL_ORDER, np.linspace(0.28, -0.28, 5), strict=True))
    for row, (factor, group, _) in enumerate(spec):
        y_pos = len(spec) - 1 - row
        for model in MODEL_ORDER:
            r = s[
                (s["model"] == model)
                & (s["factor"] == factor)
                & (s["group"] == group)
            ].iloc[0]
            ax.errorbar(
                r["slope"],
                y_pos + offsets[model],
                xerr=r["slope_sd"],
                fmt="o",
                markersize=3.5,
                color=colors[model],
                ecolor=colors[model],
                elinewidth=0.8,
                capsize=1.5,
                label=MODEL_LABEL[model] if row == 0 else None,
            )
    ax.axvline(1.0, color="k", linestyle="--", linewidth=1)
    ax.set_yticks(range(len(spec)))
    ax.set_yticklabels([label for _, _, label in reversed(spec)], fontsize=8)
    ax.set_xlabel("Calibration slope (ideal = 1)", fontsize=9)
    ax.tick_params(axis="x", labelsize=8)
    ax.set_xlim(0.25, 1.15)
    ax.legend(fontsize=7, loc="lower right", frameon=True)
    return _save(fig, path)


def main() -> None:
    argparse.ArgumentParser(description=__doc__).parse_args()
    tables = ROOT / "results" / "tables"
    figures = ROOT / "results" / "figures"
    for path in (
        leakage_figure(tables, figures / "leakage_audit.png"),
        calibration_states_figure(tables, figures / "calibration_states.png"),
        reliability_age_figure(
            ROOT / "results", figures / "reliability_age.png"
        ),
        subgroup_slopes_figure(tables, figures / "subgroup_slopes.png"),
    ):
        print(path)


if __name__ == "__main__":
    main()
