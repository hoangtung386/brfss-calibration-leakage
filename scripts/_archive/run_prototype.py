"""Prototype on fold 0, seed 0, validation rows only (protocol sec. 11)."""

import argparse
import json

from _common import ROOT
from diabetes.experiments.prototype import run_prototype
from diabetes.experiments.runner import load_dataset
from diabetes.io import load_yaml, write_json


def main() -> None:
    argparse.ArgumentParser(description=__doc__).parse_args()
    protocol = load_yaml(ROOT / "configs" / "protocol.yaml")
    data = load_dataset(ROOT, protocol)
    report = run_prototype(ROOT, data, protocol["models"], protocol)
    path = write_json(
        report, ROOT / "results" / "prototype" / "fold0_seed0.json"
    )
    summary = {
        k: {
            "fit_seconds": v["fit_seconds"],
            "best_iteration": v["best_iteration"],
            "auroc_validation": v["auroc_validation"],
        }
        for k, v in report.items()
        if isinstance(v, dict)
    }
    print(json.dumps(summary, indent=2))
    print(f"written to {path}")


if __name__ == "__main__":
    main()
