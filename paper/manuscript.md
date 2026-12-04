# Duplicate and calibration artifacts exceed model differences in a BRFSS diabetes risk benchmark

Draft v0.3, 2026-12-04. Every number cites its source file in `results/`. Related work is the only open placeholder.

---

## Abstract

Diabetes risk models were benchmarked on the CDC Diabetes Health Indicators file (229,474 rows after exact deduplication; five models; 15 outer fits). Each configuration was frozen before any test row was read. Two evaluation choices changed AUROC by more than the differences among the models. Exact deduplication before splitting raised AUROC by 0.014 (0.0137 to 0.0152), while a split by feature signature changed it by less than 0.001. Fitting an isotonic calibrator on the rows it then scores raised AUROC by 0.013 to 0.014 over the raw score, and made in-sample ECE about 0.001 against about 0.008 on held-out folds. A half-sample control gave the same inflation, so the effect is leakage, not small-cell noise. On held-out data, ORDCAL, an additive network without an active calibration penalty, ranked first on AUROC (0.8135, by 0.0014, about half a fold-to-fold SD), Brier score and sensitivity at 80%, after ranking last on validation. It passed the non-inferiority endpoint E1 against LightGBM in all three seeds. Against the registered E2 comparator its worst-group calibration error was lower in all three seeds (differences −0.004 to −0.007), but that comparator's calibration state had been selected on in-sample GECE, it has the highest held-out GECE of its model's three states in seeds 3 and 4, and against the lowest held-out state of any baseline model in the same seed ORDCAL would not pass in any seed. For ages 18 to 34, the baseline calibration slopes were 0.34 to 0.40 and ORDCAL's was 1.01. All results come from one dataset.

## 1. Introduction

Risk models for type 2 diabetes are often compared on AUROC differences of a few thousandths. In this benchmark, five models (logistic regression, LightGBM, XGBoost, CatBoost, and ORDCAL, an additive network) differ on held-out AUROC by 0.001 to 0.002 once each is evaluated under the same protocol. We ask whether two evaluation choices that look harmless move the reported numbers by more than that spread.

The first choice is duplicate handling. The CDC Diabetes Health Indicators file, derived from BRFSS, contains identical feature vectors with identical labels. A split made before removing them lets the model see test rows it was trained on. The second choice is the calibration step. A post-hoc calibrator fitted on validation rows and then scored on those same rows reports a calibration that held-out rows do not share.

We measure both on one dataset, under a protocol that fixed each model configuration before any test row was read. The main findings are:

1. Exact deduplication changes AUROC by 0.014 (0.0137 to 0.0152). Splitting by feature signature instead of at random changes it by less than 0.001.
2. Scoring a calibrator on the rows it was fitted to raises AUROC by about 0.013 over the raw score, and makes the calibration look nearly perfect: in-sample ECE is about 0.001, while held-out ECE is about 0.008.
3. Under this protocol, ORDCAL moves from last on validation to first on held-out test AUROC, Brier score and sensitivity at 80%.
4. Subgroup calibration slopes for ages 18 to 34 are about 0.34 to 0.40 for the four baselines and about 1.0 for ORDCAL.

We do not claim that any model beats the state of the art. We do not claim that the calibration penalty in ORDCAL works (Section 6).

---

## 2. Related work

Leakage is information about the target that a model should not have at prediction time (Kaufman et al., 2012, https://doi.org/10.1145/2382577.2382579). Kapoor and Narayanan surveyed published ML-based studies, found leakage in 17 fields, and proposed a taxonomy of eight leakage types (arXiv:2207.07048, https://doi.org/10.48550/arXiv.2207.07048). This paper examines two leakage routes in one tabular benchmark: duplicate records that cross the train and test split, and a calibrator scored on the rows it was fitted to.

Error estimates are optimistic when the same data guide model choice or fitting and then evaluation. Ambroise and McLachlan (2002) showed selection bias when genes were selected before cross-validation (https://doi.org/10.1073/pnas.102102699). Varma and Simon (2006) reported bias in cross-validation error when cross-validation is also used for model selection (https://doi.org/10.1186/1471-2105-7-91). Steyerberg et al. (2001) compared internal validation procedures for logistic regression (https://doi.org/10.1016/S0895-4356(01)00341-9), and Efron and Tibshirani (1997) proposed the .632+ bootstrap estimator of prediction error (https://doi.org/10.1080/01621459.1997.10474007). Hand (2006) argued that small reported differences between classifiers can be illusory (https://doi.org/10.1214/088342306000000060).

Post-hoc calibrators such as isotonic regression are standard (Zadrozny and Elkan, 2002, https://doi.org/10.1145/775047.775151; Niculescu-Mizil and Caruana, 2005, https://doi.org/10.1145/1102351.1102430). Kumar et al. (2019) found that popular recalibration methods are less calibrated than reported (arXiv:1909.10155, https://doi.org/10.48550/arXiv.1909.10155). Van Calster et al. (2016) set out a calibration hierarchy for risk models (https://doi.org/10.1016/j.jclinepi.2015.12.005). Van Calster et al. (2019) suggest a minimum of 200 patients with and 200 without the event for a precise calibration curve, citing the 2016 paper for this suggestion (https://doi.org/10.1186/s12916-019-1466-7). Zia et al. (2026) compared post-hoc calibration of gradient-boosted models with tabular foundation models in clinical prediction (https://doi.org/10.36922/AIH026320111).

Binned expected calibration error (ECE) is itself a biased estimator. Roelofs et al. (2020) show that the bias depends on the evaluation set size, and that equal-mass bins have lower bias than equal-width bins (arXiv:2012.08668, https://doi.org/10.48550/arXiv.2012.08668). Guo et al. (2017) used binned ECE to measure miscalibration of modern neural networks (arXiv:1706.04599, https://doi.org/10.48550/arXiv.1706.04599). Nixon et al. (2019) proposed alternative calibration measures for deep learning (arXiv:1904.01685, https://doi.org/10.48550/arXiv.1904.01685). Hébert-Johnson et al. (2017) define multicalibration, which asks for calibration on every identifiable subpopulation (arXiv:1711.08513, https://doi.org/10.48550/arXiv.1711.08513). Pfohl et al. (2021) evaluate fair machine learning for clinical risk prediction across subgroups (https://doi.org/10.1016/j.jbi.2020.103621). Subgroup ECE values in this paper should be read with the bias in Roelofs et al. in mind.

Diabetes risk prediction on BRFSS survey data is an established task. Xie et al. (2019) fitted eight models on the 2014 BRFSS and reported AUC from 0.718 to 0.795 (Prev Chronic Dis 2019;16:190109, https://doi.org/10.5888/pcd16.190109). Brown and Lu (2025) use BRFSS 2015 and 2021 indicators for survey-based machine learning models (https://doi.org/10.1007/978-3-031-80817-3_7). Majcherek et al. (2025) apply machine learning to diabetes risk determinants in US adults (https://doi.org/10.1371/journal.pone.0328655). Zhang (2025) compares logistic regression with machine learning models on BRFSS diabetes data (https://doi.org/10.54254/2755-2721/2025.ld28522). The benchmark dataset used here is the UCI CDC Diabetes Health Indicators release (https://doi.org/10.24432/C53919).

---

## 3. Data and protocol

Source: `docs/protocol.md` v1.3 (sections cited). Values: `configs/protocol.yaml`.

### 3.1 Data

The CDC Diabetes Health Indicators file (`dataset/original.csv`, UCI dataset 891, DOI 10.24432/C53919) has 253,680 rows. We drop the row identifier and keep 21 features and the binary label `Diabetes_binary`. The label is 1 for diabetes or prediabetes and 0 for no diabetes, as stated in the codebook (`dataset/variables.csv`, row 3) and in the UCI dataset record (`dataset/metadata.json`). The file has no missing values. The UCI record's data link points to the BRFSS annual file; we cite the DOI and do not claim a specific survey year.

We remove exact duplicates over all 21 features and the label before any split. This leaves 229,474 rows with 35,097 positives (15.3%), and removes 24,206 rows (protocol §2; checked by the `expected` values in `configs/protocol.yaml`). 1,566 feature signatures carry conflicting labels across 5,218 rows. These rows are kept and stay in the same fold (protocol §2).

Subgroups are defined from the coded columns in `configs/groups.yaml`: age (five bands, 18–34 to 70 and over), income (low, middle, high), education (no college, some college, college graduate), and sex.

### 3.2 Splits

The outer split is `StratifiedGroupKFold` with five shuffled folds. The group is the 21-feature signature. Three seeds (3, 4, 5) give 15 outer fits. Inside each outer training set, a group-aware 20% validation set is used for tuning, calibrator fitting and early stopping (protocol §3). Seed 0 was read by an earlier smoke run and is not used (protocol §3, v1.1).

### 3.3 Models

- Logistic regression: C chosen from {0.01, 0.1, 1, 10} by validation log-loss (protocol §5.1).
- LightGBM, XGBoost and CatBoost: random search over 30 configurations per fold and seed, with the search spaces in protocol §5.2.
- ORDCAL: an additive network. Ordinal variables (GenHlth, Age, Education, Income) use thermometer encoding. Each feature has a small MLP. Four pairwise interaction terms are fixed in advance: (Age, GenHlth), (Age, Income), (Education, Income), (BMI, Age). Training minimizes binary cross-entropy plus λ times a bias-corrected smooth ECE over income × education × age cells (protocol §4.1). λ is chosen from {0, 0.1, 1}. Early stopping uses validation log-loss with patience 10, up to 200 epochs.

### 3.4 Calibration states and selection

Each baseline has three states: raw scores; isotonic regression fitted on all validation rows (`isotonic_global`); and isotonic regression per cell (`isotonic_cell`). A cell is income × education × age. A cell with fewer than 500 validation rows falls back to income × education, and then to the global fit (protocol §6.2). ORDCAL has no post-hoc calibrator and is reported raw (protocol §6.1).

The selection rule uses validation metrics only (protocol §5.3). Step 1 keeps configurations whose AUROC is within 0.005 of the best. Step 2 picks the one with the lowest validation GECE, with ties within 0.001 broken by log-loss. The same rule picks the calibration state for each baseline. For the baselines, the calibrator is fitted on the same validation rows that are scored for GECE. Section 4.2 measures how much this inflates the scores.

### 3.5 Frozen refit and test access

Configurations were selected in a validation-only sweep and written to `results/selection/` (75 records, with protocol and code hashes). The official run did not search again. It refitted each frozen configuration, checked the hashes against the protocol and code, and then read the test fold once (protocol §5.4; `results/selection_used/`). Test rows were not used for any choice.

### 3.6 Metrics and endpoints

- ECE uses 10 equal-width bins (protocol §7.1). GECE is the worst ECE over the income, education and age groups that have at least 200 positives and 200 negatives (protocol §7.3; the 200/200 minimum is the one suggested by Van Calster et al., 2016, and cited in Van Calster et al., 2019). Equal-width bins carry more bias than equal-mass bins (Roelofs et al., 2020; Section 2). All 13 subgroup levels meet this rule on the pooled out-of-fold rows. Group ECE is not reported within a single test fold.
- Also reported: AUROC, Brier score, calibration slope and intercept, and observed/expected ratio.
- Sensitivity at 80% and 90% uses thresholds set on inner-validation predictions (protocol §7.1). These results are secondary.
- Endpoints (protocol §7.2). E2 (primary): GECE of ORDCAL minus GECE of the best baseline, with a 95% person-level bootstrap (2,000 resamples). E1 (non-inferiority on AUROC against LightGBM, margin −0.005). E3 (net benefit at thresholds of 10% to 20%, reported only). B1 is the leakage audit. B2 compares the three states of each baseline on held-out GECE with ORDCAL raw. B3 lists which subgroups are estimable (protocol §7.2.1).
- The E2 comparator is the baseline with the lowest mean validation GECE over the folds, chosen separately for each seed (`results/tables/comparator_s*.json`).

### 3.7 Leakage audit and calibration controls

The leakage audit fits one LightGBM model (300 trees, default parameters, seed 0) on the first outer fold, for each of four settings: dedup none or exact, and split random or by signature (`scripts/run_leakage_audit.py`). The calibration inflation analysis refits each frozen configuration once and scores each calibration state three ways: in-sample on all validation rows; two-way cross-fit, fitting on half of validation and scoring the other half; and on the held-out fold (`scripts/calibration_inflation.py`). A half-sample control fits on half of validation and scores that same half (`scripts/calibration_half.py`).

---

## 4. Results

### 4.1 Leakage from duplicate rows

| Dedup | Split | Test rows | AUROC |
|---|---|---|---|
| none | random | 50,736 | 0.82945 |
| none | signature | 50,737 | 0.82861 |
| exact | random | 45,895 | 0.81429 |
| exact | signature | 45,895 | 0.81488 |

Source: `results/tables/leakage_audit.csv`. Figure: `results/figures/leakage_audit.png`.

Exact deduplication lowers AUROC by 0.0152 under a random split and by 0.0137 under a signature split. Changing the split rule from random to signature moves AUROC by 0.0008 without deduplication and by 0.0006 with it (the signature split is higher in that case). Duplicate removal therefore has an effect about twenty times the split effect, and the split rule does not explain the leakage.

Two caveats apply. The table covers one model, one seed and one fold. Exact deduplication also shrinks the test set from 50,736 to 45,895 rows, so the dedup comparison scores the same model on different rows. The gap is large relative to the split effect, but a replication with more seeds and folds would separate the two (Section 6).

### 4.2 In-sample calibration inflates the score it is fitted to

Source: `results/tables/calibration_inflation.csv`, means over 15 outer folds. "In" is a calibrator fitted and scored on all validation rows. "cf" is the two-way cross-fit on validation. "test" is a calibrator fitted on all validation rows and scored on the held-out fold.

| Model | State | AUROC in | AUROC cf | AUROC test | in − raw | cf − raw | in − cf |
|---|---|---|---|---|---|---|---|
| CatBoost | isotonic_cell | 0.82991 | 0.81133 | 0.81210 | +0.01275 | −0.00583 | +0.01857 |
| CatBoost | isotonic_global | 0.81823 | 0.81584 | 0.81641 | +0.00106 | −0.00132 | +0.00239 |
| CatBoost | raw | 0.81716 | 0.81716 | 0.81676 | 0 | 0 | 0 |
| LightGBM | isotonic_cell | 0.82952 | 0.81080 | 0.81170 | +0.01265 | −0.00607 | +0.01872 |
| LightGBM | isotonic_global | 0.81791 | 0.81557 | 0.81595 | +0.00104 | −0.00131 | +0.00235 |
| LightGBM | raw | 0.81687 | 0.81687 | 0.81635 | 0 | 0 | 0 |
| XGBoost | isotonic_cell | 0.82968 | 0.81091 | 0.81190 | +0.01273 | −0.00605 | +0.01877 |
| XGBoost | isotonic_global | 0.81801 | 0.81549 | 0.81613 | +0.00105 | −0.00147 | +0.00252 |
| XGBoost | raw | 0.81696 | 0.81696 | 0.81650 | 0 | 0 | 0 |
| Logistic reg. | isotonic_cell | 0.82116 | 0.80114 | 0.80372 | +0.01436 | −0.00566 | +0.02002 |
| Logistic reg. | isotonic_global | 0.80792 | 0.80525 | 0.80659 | +0.00112 | −0.00155 | +0.00267 |
| Logistic reg. | raw | 0.80680 | 0.80680 | 0.80693 | 0 | 0 | 0 |
| ORDCAL | raw | 0.81368 | 0.81368 | 0.81347 | 0 | 0 | 0 |

The gap in − cf for the isotonic_cell state is 0.019 for the tree models and 0.020 for logistic regression. It has two parts. The first is the inflation from scoring the rows used to fit the calibrator: in − raw, about 0.013 for the tree models and 0.014 for logistic regression. This is the quantity the Abstract reports. The second part is a loss from cross-fitting: cf − raw, about −0.006 for every model. The two parts sum to the gap (0.013 + 0.006 = 0.019 for CatBoost). The half-sample control below tests whether cell size explains the gap.

The calibration error shows the same pattern. For the isotonic_cell state of the tree models, overall ECE is 0.0007 to 0.0008 in-sample, 0.0097 to 0.0103 cross-fit, and 0.0079 to 0.0084 on the held-out fold. The raw tree models have held-out ECE of 0.0032 to 0.0035. The in-sample calibration looks almost perfect and is not.

**Half-sample control** (`results/tables/calibration_half.csv`, 15 folds, 4 baselines). A calibrator fitted on half of validation and scored on that same half gives an AUROC gain over the raw score of the same half (`rawA`) of 0.0137 for CatBoost, 0.0137 for LightGBM, 0.0153 for logistic regression and 0.0139 for XGBoost (isotonic_cell). The full-validation in-sample gain (in − raw) is 0.0128, 0.0127, 0.0144 and 0.0127. Halving the validation set therefore does not reduce the inflation. It raises it slightly (0.0137 to 0.0153 at half size against 0.0127 to 0.0144 at full size), consistent across all four baselines. The inflation is as large as at full size. The rule fixed before the run said that half ≈ in means leakage, and the text above stands. In-sample ECE at half size is 0.0010 to 0.0011, close to 0.0007 to 0.0008 at full size. The cross-fit loss (cf − raw ≈ −0.006) is a separate effect. Test AUROC agrees with cf within 0.001 for the three tree models, so it is not an artifact of the cross-fit procedure.

### 4.3 Ranking reverses between validation and test

| Model | State | AUROC validation (in-sample for baselines) | AUROC test | Brier test | Sens@80 test |
|---|---|---|---|---|---|
| CatBoost | isotonic_cell | 0.82991 | 0.81210 | 0.10661 | 0.78121 |
| XGBoost | isotonic_cell | 0.82968 | 0.81190 | 0.10666 | 0.78051 |
| LightGBM | isotonic_cell | 0.82952 | 0.81170 | 0.10666 | 0.78093 |
| Logistic reg. | isotonic_cell | 0.82116 | 0.80372 | 0.10853 | 0.78405 |
| ORDCAL | raw | 0.81368 | 0.81347 | 0.10607 | 0.79980 |

Sources: `results/tables/paper_ranking.csv` (validation and test AUROC), `results/tables/fold_summary.csv` (Brier and Sens@80, means over 15 folds).

On validation, ORDCAL is last of the five. The baselines' validation AUROC is in-sample for their calibrator (Section 4.2), so their place in that column is inflated. On held-out folds, ORDCAL is first on AUROC, Brier score and Sens@80.

ORDCAL's validation AUROC (0.81368) and test AUROC (0.81347) differ by 0.0002. ORDCAL has no post-hoc calibrator, so its validation score carries no calibrator inflation. This match is a weaker control than it looks. The validation rows were used for tuning and early stopping, and the cross-fit validation AUROC of the baselines (0.8108 to 0.8113 for the tree models) is also within 0.001 of their test AUROC. The comparison that carries the argument is in-sample against cross-fit validation within the same baseline, not ORDCAL against the baselines.

ORDCAL's test AUROC leads the best baseline (CatBoost, 0.81210) by 0.0014. The fold standard deviation is about 0.0027, so the lead is about half a fold standard deviation. The paired per-seed bootstrap against LightGBM gives a lower bound above zero in all three seeds (Section 4.4).

### 4.4 Endpoints

Source: `results/endpoints.json`; table `results/tables/paper_endpoints.csv`. Differences are ORDCAL minus the comparator (E2) or minus LightGBM (E1, E3). Intervals are 95% person-level bootstrap intervals with 2,000 resamples.

| Seed | E2 comparator | GECE ORDCAL | GECE comparator | E2 diff [95% CI] | E2 | E1 diff [95% CI] | E1 | E3 diff [95% CI] | E3 |
|---|---|---|---|---|---|---|---|---|---|
| 3 | XGBoost | 0.00573 | 0.01313 | −0.00741 [−0.00914, −0.00374] | pass | +0.00165 [+0.00091, +0.00236] | pass | +0.00022 [−0.00007, +0.00049] | fail (report only) |
| 4 | CatBoost | 0.00674 | 0.01075 | −0.00401 [−0.00575, −0.00108] | pass | +0.00176 [+0.00110, +0.00247] | pass | +0.00027 [−0.00001, +0.00052] | fail (report only) |
| 5 | Logistic reg. | 0.00676 | 0.01287 | −0.00610 [−0.00818, −0.00236] | pass | +0.00189 [+0.00117, +0.00263] | pass | +0.00030 [+0.00002, +0.00057] | pass (report only) |

E1 passes in 3 of 3 seeds, E2 in 3 of 3, and E3 in 1 of 3. E3 is reported and does not decide anything (protocol §7.2).

The comparator changes by seed, and each comparator's GECE is taken in its selected calibration state. The comparator was chosen on validation GECE, which for the baselines is in-sample (Limitation 1). Section 4.4.1 shows what that choice implies for E2.

#### 4.4.1 Endpoint B2: held-out GECE of every state

Source: `results/tables/paper_b2_states.csv` (mean over seeds) and `results/tables/paper_b2_states_by_seed.csv`. GECE is computed on the pooled out-of-fold test predictions of each seed.

| Model | State | GECE (mean of 3 seeds) | ECE overall (mean) |
|---|---|---|---|
| CatBoost | isotonic_cell (selected) | 0.01276 | 0.00750 |
| CatBoost | isotonic_global | 0.00419 | 0.00130 |
| CatBoost | raw | 0.00424 | 0.00197 |
| LightGBM | isotonic_cell (selected) | 0.01222 | 0.00732 |
| LightGBM | isotonic_global | 0.00382 | 0.00123 |
| LightGBM | raw | 0.00483 | 0.00222 |
| XGBoost | isotonic_cell (selected) | 0.01169 | 0.00719 |
| XGBoost | isotonic_global | 0.00429 | 0.00157 |
| XGBoost | raw | 0.00421 | 0.00160 |
| Logistic reg. | isotonic_cell (selected) | 0.01208 | 0.00716 |
| Logistic reg. | isotonic_global | 0.02131 | 0.00128 |
| Logistic reg. | raw | 0.02482 | 0.01179 |
| ORDCAL | raw | 0.00641 | 0.00355 |

For the three tree models, the selected isotonic_cell state has the highest held-out GECE of their three states, about 0.012 against 0.004 for the other two. ORDCAL's GECE is 0.0064, between them. For logistic regression the selected state is the best of its three (0.0121, against 0.0213 and 0.0248), and it is still about twice ORDCAL's GECE.

Per seed, the lowest baseline GECE on held-out data is below ORDCAL's in all three seeds. The lowest value is LightGBM isotonic_global in seeds 3 and 4 (0.0034 and 0.0036, against ORDCAL's 0.0057 and 0.0067), and CatBoost isotonic_global in seed 5 (0.0039, against 0.0068) (`results/tables/paper_b2_states_by_seed.csv`). These states were picked on held-out data, so this is a post-hoc comparison, not an endpoint. It shows that E2 passes because the comparator uses the isotonic_cell state, which the in-sample rule selected.

### 4.5 Subgroup calibration

Source: `results/tables/paper_subgroups.csv` (selected states, pooled out-of-fold rows, mean slope over three seeds). Every subgroup level meets the protocol's size rule on the pooled out-of-fold rows (at least 200 positives and 200 negatives; `eligible` in `results/tables/subgroup_calibration.csv`). Within one test fold, the age band 18–34 has about 106 positives and is not reported per fold (protocol §2.1, §7.3).

| Age | CatBoost | LightGBM | XGBoost | Logistic reg. | ORDCAL |
|---|---|---|---|---|---|
| 18–34 | 0.363 | 0.343 | 0.379 | 0.396 | 1.007 |
| 35–44 | 0.700 | 0.718 | 0.714 | 0.690 | 1.041 |
| 45–59 | 0.755 | 0.757 | 0.752 | 0.761 | 1.032 |
| 60–69 | 0.786 | 0.778 | 0.779 | 0.797 | 1.030 |
| 70+ | 0.726 | 0.724 | 0.721 | 0.712 | 0.957 |

A calibration slope of 1 is ideal. Slopes below 1 mean the predicted probabilities are too extreme. The baselines have slopes of 0.69 to 0.80 in most age bands and 0.34 to 0.40 for ages 18 to 34. ORDCAL's slopes are between 0.96 and 1.04 in every band. The slope for 18 to 34 varies across seeds, with a standard deviation of 0.06 for CatBoost, 0.09 for XGBoost and 0.01 for logistic regression, so the point estimate is less stable than the table suggests.

Income and education show the same direction on a smaller scale. For the baselines, the low-income slope is 0.74 to 0.76 and the high-income slope is 0.72 to 0.75. For ORDCAL, the low-income slope is 0.971 and the high-income slope is 1.033. Among the baselines, the subgroup differences are small compared with the gap to ORDCAL.

This table covers each model's selected state only. Subgroup calibration of the other states is not reported.

---

## 5. Discussion

**Two evaluation choices, one ranking.** Exact deduplication moves AUROC by 0.014, and the in-sample calibration step moves it by about 0.013 to 0.014. Both are larger than the spread of the five models on held-out data (0.8037 to 0.8135). A benchmark that ignores either choice would rank the models on a basis that does not hold on new rows.

**Calibrating on the fitting rows.** A calibrator scored on the rows it was fitted to looks nearly perfect. Here its in-sample ECE is about 0.001, and on held-out folds it is about 0.008. The selection rule in this protocol chose the calibration state with the in-sample GECE, so it selected the state that looked best on the rows it was fitted to. On held-out data, that state was the worst of the three for the tree models (Section 4.4.1). Anyone who picks a calibrator on the data they also tune on should expect this.

The same artifact reaches the endpoint: the rule that inflated the calibration score in Section 4.2 also selected the E2 comparator, and that choice is what makes E2 pass.

**Post-hoc calibration and the training penalty.** The penalty in ORDCAL does not act in this run (Limitation 2). The comparison here therefore tests a model without a working penalty against post-hoc calibration of other models. ORDCAL's held-out GECE of 0.0064 is below the selected isotonic_cell state of every baseline, but above the raw and isotonic_global states of the tree models (Section 4.4.1). The data do not show whether a training-time calibration penalty that works would beat post-hoc calibration. A fair test needs a calibration state chosen without in-sample calibration metrics.

**Subgroup estimability.** Calibration slopes can be estimated for the five age bands at the pooled out-of-fold level, but not within a single fold. The slope for the youngest band differs by model (0.34 to 1.01) and by seed. A report should give slopes and counts for each subgroup, not only a worst-group ECE, and should mark groups too small to judge.

**Recommendations.** (a) Remove exact duplicates before any split, and report how much they change the metric. (b) Do not describe a calibrator's in-sample metrics as held-out performance. (c) Choose the calibration state on cross-fitted or inner held-out validation, and report all states on the test folds. (d) Report subgroup slopes with counts, and mark the groups too small to judge.

---

## 6. Limitations

1. **The E2 comparator is chosen on in-sample GECE, and its state is the in-sample-selected one.** The baselines' validation GECE, used to choose the comparator and the calibration state, is computed on the rows their calibrator was fitted on (Section 4.2). The E2 comparator is the selected isotonic_cell state, which has the highest held-out GECE of the three states for the tree-model comparators (Section 4.4.1). E2 passes against that comparator. Against the lowest-GECE baseline state in each seed, it would not pass (Section 4.4.1). The E2 definition was fixed before the results and is reported unchanged. This limitation is stated, not repaired.

2. **The calibration penalty in ORDCAL does not act.** In the frozen run, the selected λ was 0 in 2 of 15 folds, 0.1 in 4 and 1 in 9 (`results/selection_used/ordcal_*.json`). A separate diagnostic search, which ran with λ up to 10, found λ = 0 in 6 of 15 folds (`docs/CHOT_HUONG_A.md`, §1). In that diagnostic the penalty is about 0.02% of the binary cross-entropy at λ ≤ 10 (`docs/CHOT_HUONG_A.md`). ORDCAL, as run, is an additive network with no working penalty. The paper does not say that ORDCAL optimizes calibration during training, and the results do not support that statement.

3. **One dataset.** All results come from the CDC Diabetes Health Indicators file.

4. **The leakage audit is small.** `results/tables/leakage_audit.csv` has four rows: one model (LightGBM, default parameters), one seed and one fold per setting. Exact deduplication also changes the test set, so the dedup effect mixes removed duplicate test rows with changes in the training data. A replication with 60 fits (about one hour) would give a spread for the audit. It is optional and was not run.

5. **The ORDCAL validation match is not a clean natural control.** ORDCAL's validation rows were used for tuning and early stopping. Its validation AUROC matching its test AUROC (0.0002) does not by itself show the absence of inflation. The baselines' cross-fit validation also lies within 0.001 to 0.003 of their test AUROC.

6. **Sensitivity thresholds for the baselines come from in-sample predictions.** The thresholds for Sens@80 and Sens@90 are set on inner-validation predictions. For the baselines these are calibrated in-sample predictions (`src/diabetes/experiments/fold.py`). Sensitivity results are secondary for this reason.

7. **The ORDCAL ablations were not run in this output.** `configs/protocol.yaml` lists three ablations (noPen, noOrd, noInt). `results/tables/ablation_summary.csv` contains only ORDCAL. The paper makes no claim about the ablations.

8. **The subgroup analysis covers selected states.** Slopes and ECE by subgroup are given for the state each rule selected. Other states appear only in the aggregate table (Section 4.4.1).

9. **Documentation discrepancies.** `docs/HANDOFF.md` §2.5 gives an age 18–34 slope of 0.295, which does not match `results/tables/subgroup_calibration.csv` (0.34 to 0.40 for the baselines). `docs/HANDOFF.md` §5 named the inflation quantity as in − cf; it was corrected to in − raw on 2026-12-04 (commit 90df63b). The header of `configs/protocol.yaml` says "v1.2 (pending approval)", while `docs/protocol.md` is v1.3. Neither file was edited for this draft.

---

## 7. Conclusion

In this BRFSS-derived dataset, exact duplicates and in-sample calibration each inflate AUROC by about 0.014, which is more than the spread among the five models on held-out data. Under the registered protocol, ORDCAL ranks first on held-out AUROC (by 0.0014, about half a fold-to-fold SD), Brier score and Sens@80. It passes the non-inferiority endpoint E1 in all three seeds. Its pass on E2 does not survive inspection. The registered comparator was chosen on in-sample GECE. In seeds 3 and 4 that comparator's isotonic_cell state has the highest held-out GECE of its model's three states; in seed 5 the comparator is logistic regression, and its isotonic_cell state is below its raw and isotonic_global states. Against the lowest held-out state of any baseline model in the same seed, ORDCAL would not pass in any seed. The penalty that gives ORDCAL its name does not act in this run. The subgroup analysis shows that baseline calibration slopes fall to 0.34 to 0.40 for ages 18 to 34, while ORDCAL's slope is 1.01 in that band.

---


## Data and code availability

The data are the CDC Diabetes Health Indicators file distributed by the UCI Machine Learning Repository (dataset 891, DOI 10.24432/C53919). The label definition follows `dataset/variables.csv` (row 3). The analysis code, the 75 frozen selection records, the result tables and the figures are in the project repository. The commands that reproduce each table and figure are in `results/REPRODUCE.md`. The repository is not yet public, and the release statement is pending the authors' decision.
