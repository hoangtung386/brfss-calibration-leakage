"""Write the outer fold indices for each seed in configs/protocol.yaml."""

import argparse

from _common import ROOT
from diabetes.data.splits import make_folds
from diabetes.experiments.runner import load_dataset
from diabetes.io import load_yaml, write_json


def main() -> None:
    argparse.ArgumentParser(description=__doc__).parse_args()
    protocol = load_yaml(ROOT / "configs" / "protocol.yaml")
    data = load_dataset(ROOT, protocol)
    for seed in protocol["seeds"]:
        folds = make_folds(data.y, data.signatures, protocol["n_splits"], seed)
        write_json(
            [
                {"fold": i, "fit": f.tolist(), "test": t.tolist()}
                for i, (f, t) in enumerate(folds)
            ],
            ROOT / "results" / "splits" / f"seed_{seed}.json",
        )
        print(f"seed {seed}: {len(folds)} folds written")


if __name__ == "__main__":
    main()
