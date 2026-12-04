"""Run the (model, seed, fold) grid from configs/protocol.yaml."""

import argparse

from _common import ROOT
from diabetes.experiments.runner import run_grid


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--models", nargs="*", default=None)
    parser.add_argument("--seeds", nargs="*", type=int, default=None)
    parser.add_argument(
        "--mode",
        choices=["frozen", "tune"],
        default=None,
        help="frozen refit of the freeze records, or re-tune every candidate",
    )
    args = parser.parse_args()
    frozen = None if args.mode is None else args.mode == "frozen"
    metrics = run_grid(ROOT, args.models, args.seeds, frozen=frozen)
    print(metrics.groupby("model")[["auroc", "brier", "o_e"]].mean())


if __name__ == "__main__":
    main()
