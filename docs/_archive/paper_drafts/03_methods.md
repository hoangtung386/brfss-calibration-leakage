# 3. Data and protocol

## 3.1 Data

We used the BRFSS 2015 extract in `dataset/original.csv` (253,680 rows, 23 columns). We dropped the row index column `ID` and kept 21 features. The label is the binary `Diabetes_binary` (1 = diabetes or prediabetes). The data contain no missing values.

We removed exact duplicates over all 21 features and the label before any split. This left 229,474 rows, of which 35,097 (15.29%) are positive. The duplicate-free data are used for model training and evaluation. The original, non-deduplicated file is kept only for the leakage audit in Section 4.1.

Within the deduplicated data, 1,566 feature signatures carry conflicting labels (5,218 rows). We kept these rows. Each signature group stays in one fold, so conflicting rows never cross the train/test boundary.

## 3.2 Splits

We grouped rows by their 21-feature signature. We used `StratifiedGroupKFold` with 5 folds, stratified on the label and shuffled with random seeds 3, 4 and 5. Each seed gives 5 outer folds, so the study has 15 outer train/test splits in total.

Inside each outer training set, one further grouped, stratified 5-fold split takes its first fold as an internal validation set (about 20% of the training rows). Hyperparameters, early stopping and calibrator fitting use only this internal validation set. The outer test set of each fold is read once, after the configuration is frozen (Section 3.5).

## 3.3 Models

We compare five models.

- **ORDCAL** (`ordcal`): an additive network trained from scratch. Each feature has its own small MLP (16 hidden units, GELU). Four fixed pairwise interaction terms (Age × GenHlth, Age × Income, Education × Income, BMI × Age) each have a small MLP. Ordinal features (GenHlth, Age, Education, Income) use thermometer encoding. The loss is binary cross-entropy plus λ times a smooth, bias-corrected, cell-wise ECE penalty. The penalty is computed over income × education × age cells with at least 50 rows per batch.
- **Logistic regression** (`logreg`): z-scored inputs, C chosen from {0.01, 0.1, 1, 10} by validation log-loss.
- **LightGBM, XGBoost, CatBoost** (`lightgbm`, `xgboost`, `catboost`): gradient-boosted trees, each tuned by random search over 30 configurations on the internal validation set. Search spaces are in `configs/models/*.yaml`.

The same search seed is used for every model within a fold and seed.

## 3.4 Post-hoc calibration of baselines

Each baseline is evaluated in three states, all fitted on the internal validation set only:

1. `raw`: the model's probabilities as output.
2. `isotonic_global`: one isotonic regression over all rows.
3. `isotonic_cell`: one isotonic regression per income × education × age cell. Cells with fewer than 500 internal-validation rows are merged to income × education, and then to the global level.

ORDCAL has no post-hoc calibrator and is reported raw.

The baseline state in the main comparison is chosen on the internal validation set by the selection rule in Section 3.6. The other two states are reported in full.

## 3.5 Frozen refit

Tuning and selection are separate steps. First, a validation-only sweep writes candidate records. Then `scripts/freeze_selection.py` applies the selection rule and writes one frozen record per model, seed and fold. Each record stores the protocol hash and the code hash.

The official run does not search again. For each fold it refits the frozen configuration on the training rows, fits the calibrator on the internal validation set, and checks the protocol and code hashes before it reads the test set. Any mismatch stops the run before the test rows are read. The reported numbers come from this refit.

## 3.6 Selection rule

Applied to every model, the rule has two steps on the internal validation set.

1. Keep configurations whose validation AUROC is within 0.005 of the best validation AUROC for that model.
2. Among those, choose the configuration with the lowest worst-group ECE. Ties within 0.001 go to the lower validation log-loss.

The rule was registered before the test set was read and was not changed afterwards. On validation, the second step reduced to log-loss in 15 of 15 folds, which means the calibration term did not discriminate between candidates. We report this as a finding (Section 4.3 and Limitations), not as evidence that the penalty worked.

## 3.7 Endpoints and metrics

- **Worst-group ECE (GECE):** the maximum of the ten-bin ECE over eligible groups in income, education and age. A group is eligible for ECE if it has at least 200 positive and 200 negative rows in the pooled out-of-fold predictions of one seed.
- **E1 (non-inferiority, secondary):** the out-of-fold AUROC difference between ORDCAL and tuned LightGBM must have a 95% bootstrap lower bound above −0.005.
- **E2 (primary):** GECE of ORDCAL minus GECE of the best baseline, on pooled out-of-fold predictions. The difference must be negative with a 95% bootstrap interval that excludes zero, in all three seeds.
- **E3 (report only):** net benefit at thresholds of 10–20%.
- **B1, B2, B3 (benchmark endpoints):** the duplicate-removal effect on AUROC (B1), the test GECE of each baseline state against ORDCAL raw (B2), and the subgroup calibration table with its cell sizes (B3).

Bootstrap resamples rows with 2,000 draws, using the same row indices for every model in a pair. We do not average across seeds to make a pass or fail decision.

## 3.8 Comparator for E2

The baseline comparator for E2 is the baseline whose selected state has the lowest GECE on internal validation, fixed before the test set was read. The comparator selection used in-sample validation scores for the baselines, so it may favour one baseline over another. Section 4.3 discusses this limitation.
