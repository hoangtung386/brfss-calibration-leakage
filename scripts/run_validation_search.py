"""Overnight validation-only search: tune every model on one fold's fit set.

Never reads test rows. Results go to results/validation_only/.
"""

import argparse
from pathlib import Path

from _common import ROOT
from diabetes.experiments.runner import load_dataset
from diabetes.experiments.validation_search import run_validation_search
from diabetes.io import load_yaml


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--models", nargs="*", default=None)
    parser.add_argument("--seed", type=int, default=3)
    parser.add_argument("--fold", type=int, default=0)
    args = parser.parse_args()
    protocol = load_yaml(ROOT / "configs" / "protocol.yaml")
    data = load_dataset(ROOT, protocol)
    models = args.models or protocol["models"]
    out_dir = Path(ROOT) / "results" / "validation_only"
    summary = run_validation_search(
        ROOT, data, models, args.seed, args.fold, protocol, out_dir
    )
    for name, info in summary["models"].items():
        print(name, info["status"], round(info.get("fit_seconds_total", 0)))


if __name__ == "__main__":
    main()
