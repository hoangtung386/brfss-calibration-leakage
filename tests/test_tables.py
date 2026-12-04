"""Reporting tables (protocol sec. 8): the ORDCAL ablation summary."""

import numpy as np
import pandas as pd

from diabetes.reporting.tables import ABLATION_MODELS, ablation_table


def _predictions(n=6000, seed=0):
    rng = np.random.default_rng(seed)
    p = rng.uniform(0.05, 0.95, n)
    y = (rng.random(n) < p).astype(int)
    labels = pd.DataFrame(
        {
            "income_group": rng.choice(["low", "middle", "high"], n),
            "education_group": rng.choice(
                ["no_college", "some_college", "college_grad"], n
            ),
            "age_group": rng.choice(
                ["18-34", "35-44", "45-59", "60-69", "70+"], n
            ),
        }
    )
    frames = []
    for model in (*ABLATION_MODELS, "lightgbm"):
        for seed_ in (3, 4):
            frame = labels.copy()
            frame["model"] = model
            frame["seed"] = seed_
            frame["state"] = "raw"
            frame["selected"] = True
            frame["y"] = y
            frame["p"] = p
            frame["id_row"] = np.arange(n)
            frames.append(frame)
    return pd.concat(frames, ignore_index=True)


def test_ablation_table_has_every_variant_and_numbers():
    table = ablation_table(_predictions())
    assert list(table["model"]) == sorted(ABLATION_MODELS)
    assert {"gece_mean", "gece_std", "auprc_mean", "auroc_mean"} <= set(
        table.columns
    )
    assert table.drop(columns="model").notna().all().all()
