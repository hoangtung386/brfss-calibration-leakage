"""Build tables, figures and endpoints E1, E2, E3 from results/."""

import argparse

from _common import ROOT
from diabetes.io import load_yaml, read_results, write_json
from diabetes.reporting.endpoints import choose_comparator, evaluate_endpoints
from diabetes.reporting.figures import build_figures
from diabetes.reporting.tables import build_tables


def main() -> None:
    argparse.ArgumentParser(description=__doc__).parse_args()
    protocol = load_yaml(ROOT / "configs" / "protocol.yaml")
    out = ROOT / "results"
    print(build_tables(out))
    print(build_figures(out))
    comparators = {
        seed: choose_comparator(
            out, protocol["baselines"], seed, protocol["n_splits"]
        )["model"]
        for seed in protocol["seeds"]
    }
    predictions = read_results(out / "predictions", "*.parquet")
    report = evaluate_endpoints(
        predictions,
        comparators,
        protocol["endpoints"]["reference_model"],
        protocol,
    )
    write_json(report, out / "endpoints.json")
    print({k: v for k, v in report.items() if k != "per_seed"})


if __name__ == "__main__":
    main()
