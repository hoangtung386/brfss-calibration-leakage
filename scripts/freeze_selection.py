"""Freeze the validation-chosen configuration of every model, seed and fold.

Reads the validation sweep in results/validation_only/, re-applies the
selection rule of protocol sec. 5.3 to each search table, and checks that it
picks the candidate recorded by the sweep. Writes one JSON per (model, seed,
fold) to results/selection/, with the protocol and code hashes, and a
validation summary (mean and sd over seeds and folds). Never reads test rows.
"""

import argparse

import pandas as pd

from _common import ROOT
from diabetes.io import (
    code_hash,
    load_yaml,
    read_json,
    sha256_file,
    write_json,
)
from diabetes.tuning import select_candidate

SWEEP = ROOT / "results" / "validation_only"
OUT = ROOT / "results" / "selection"
# best_iteration is 1-based. Early stopping at epoch e (0-based, e <= 199)
# leaves best_iteration <= e - 9 <= 190, so a larger value means the run used
# all MAX_EPOCHS = 200 (protocol sec. 5.2).
CAP_BEST = 190


def main() -> None:
    argparse.ArgumentParser(description=__doc__).parse_args()
    protocol = load_yaml(ROOT / "configs" / "protocol.yaml")
    tuning = protocol["tuning"]
    proto_hash = sha256_file(ROOT / "configs" / "protocol.yaml")
    doc_hash = sha256_file(ROOT / "docs" / "protocol.md")
    cod_hash = code_hash(ROOT)
    rows = []
    for model in protocol["models"]:
        spec = load_yaml(ROOT / "configs" / "models" / f"{model}.yaml")
        method = spec.get("selection", "gece")
        for seed in protocol["seeds"]:
            for fold in range(protocol["n_splits"]):
                stem = f"{model}_s{seed}_f{fold}"
                search = pd.read_csv(SWEEP / f"{stem}_search.csv")
                record = read_json(SWEEP / f"{stem}.json")
                pos = select_candidate(
                    search,
                    method,
                    tuning["auroc_tolerance"],
                    tuning["gece_tie_tolerance"],
                )
                chosen = int(search.loc[pos, "candidate"])
                if chosen != record["validation"]["candidate"]:
                    raise RuntimeError(
                        f"{stem}: rule picks {chosen}, sweep recorded "
                        f"{record['validation']['candidate']}"
                    )
                rows.append(
                    {
                        "model": model,
                        "seed": seed,
                        "fold": fold,
                        "candidate": chosen,
                        "state": record["state"],
                        "auroc": record["validation"]["auroc"],
                        "gece": record["validation"]["gece"],
                        "logloss": record["validation"]["logloss"],
                        "best_iteration": None
                        if pd.isna(search.loc[pos, "best_iteration"])
                        else int(search.loc[pos, "best_iteration"]),
                        "candidates": len(search),
                        "candidates_near_cap": int(
                            (search["best_iteration"] > CAP_BEST).sum()
                        )
                        if model == "ordcal"
                        else None,
                    }
                )
                write_json(
                    {
                        "model": model,
                        "seed": seed,
                        "fold": fold,
                        "selection_rule": method,
                        "candidate": chosen,
                        "params": record["params"],
                        "state": record["state"],
                        "validation": record["validation"],
                        "protocol_sha256": proto_hash,
                        "protocol_doc_sha256": doc_hash,
                        "code_sha256": cod_hash,
                        "source": f"results/validation_only/{stem}.json",
                        "test_rows_read": False,
                    },
                    OUT / f"{stem}.json",
                )
    table = pd.DataFrame(rows)
    summary = (
        table.groupby("model")[["auroc", "gece", "logloss"]]
        .agg(["mean", "std"])
        .round(5)
    )
    summary.columns = [f"{a}_{b}" for a, b in summary.columns]
    summary["pairs"] = table.groupby("model").size()
    summary["candidates_near_cap"] = table.groupby("model")[
        "candidates_near_cap"
    ].sum()
    print(summary.to_string())
    table.to_csv(OUT / "selected_validation.csv", index=False)
    summary.to_csv(OUT / "validation_summary.csv")
    print(f"protocol {proto_hash[:12]} code {cod_hash[:12]}")


if __name__ == "__main__":
    main()
