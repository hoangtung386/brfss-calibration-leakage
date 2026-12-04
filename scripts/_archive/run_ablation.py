"""Run the three ORDCAL ablations for every seed (protocol sec. 4.1d)."""

import argparse

from _common import ROOT
from diabetes.experiments.ablation import OVERRIDES, run_ablation
from diabetes.experiments.runner import load_dataset
from diabetes.io import load_yaml


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--variants", nargs="*", default=list(OVERRIDES))
    args = parser.parse_args()
    protocol = load_yaml(ROOT / "configs" / "protocol.yaml")
    data = load_dataset(ROOT, protocol)
    for variant in args.variants:
        for seed in protocol["seeds"]:
            run_ablation(ROOT, data, variant, seed, protocol, ROOT / "results")
            print(f"{variant} seed {seed}: done")


if __name__ == "__main__":
    main()
