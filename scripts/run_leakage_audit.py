"""Measure AUROC changes from dedup and from the split rule (sec. 9)."""

import argparse

from _common import ROOT
from diabetes.data.load import load_original
from diabetes.experiments.leakage_audit import audit
from diabetes.io import write_table


def main() -> None:
    argparse.ArgumentParser(description=__doc__).parse_args()
    raw = load_original(ROOT / "dataset" / "original.csv")
    table = audit(raw)
    print(table)
    write_table(table, ROOT / "results" / "tables" / "leakage_audit.csv")


if __name__ == "__main__":
    main()
