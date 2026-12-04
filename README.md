# Duplicate and calibration artifacts exceed model differences in a BRFSS diabetes risk benchmark

Reproduction package.

This repository measures two evaluation artifacts in a diabetes risk benchmark built on BRFSS survey data. The first is exact duplicate records that cross the train and test split. The second is a calibrator that is fitted and scored on the same validation rows. Each artifact changes held-out AUROC by more than the differences among five models (logistic regression, LightGBM, XGBoost, CatBoost, and ORDCAL, an additive network). Each configuration was frozen before any test row was read, and the official run did not retrain or re-search. The manuscript is in preparation and has not been submitted anywhere.

## Data

- Source: the CDC Diabetes Health Indicators file, distributed by the UCI Machine Learning Repository (dataset 891, DOI [10.24432/C53919](https://doi.org/10.24432/C53919)).
- File: `dataset/original.csv`, 253,680 rows. It is read-only.
- Label: `Diabetes_binary`. The label is 1 for diabetes or prediabetes and 0 for no diabetes, as stated in `dataset/variables.csv` (row 3).
- After exact deduplication over all 21 features and the label, 229,474 rows remain.
- The UCI record links to the BRFSS annual file. This repository does not claim a specific survey year.

## Structure

```
paper/tex/        LaTeX manuscript (main.tex, sections/, tables/, figures/, refs.bib)
                  Built PDF: paper/tex/main.pdf
results/          Frozen outputs used in the paper (selection records, tables, figures)
                  Reproduction steps: results/REPRODUCE.md
configs/          Frozen protocol and model search spaces
src/diabetes/     Library: data, models, calibration, metrics, experiments, reporting
scripts/          Command-line entry points (thin wrappers)
tests/            Unit and protocol tests
docs/             Protocol (docs/protocol.md) and design notes (Vietnamese)
dataset/          Source data (read-only)
```

## Reproduce

Requires Python 3.11 or later and [uv](https://docs.astral.sh/uv/).

```bash
uv sync
uv run pytest
```

Then follow `results/REPRODUCE.md` for the table and figure commands. Table generation for the paper: `python scripts/make_latex_tables.py`. Build the PDF: `cd paper/tex && latexmk -pdf main.tex`.

## Reproducibility note

The official run used code_sha256 `6f6b7f63`, which corresponds to git tag `pre-reset` (commit `4ffc24e`). A later commit changed one output path in `src/`, so the current source tree has a different hash. `results/REPRODUCE.md` explains how to re-execute under the frozen guard.

## License

Code: MIT License (see `LICENSE`). The license applies to the code only. The data are distributed under the terms of the UCI Machine Learning Repository (see DOI above).

## Citation

See `CITATION.cff`. Paper citation will be added after publication.

## Contact

Tung H. V. Le, Hanoi University of Science and Technology, Vietnam. Tung.LVH239E@sis.hust.edu.vn
