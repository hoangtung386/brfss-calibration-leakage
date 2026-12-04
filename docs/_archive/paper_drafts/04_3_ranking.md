## 4.3 Ranking reversal

Table 3 gives the selected state of each model. Validation AUROC for the four baselines is in-sample, because their calibrators were fitted on the same validation rows (Section 4.2). ORDCAL has no calibrator, so its validation AUROC is an honest out-of-sample number.

| Model | Selected state | Validation AUROC (internal, see note) | Test AUROC, mean of 15 folds | Test AUROC, SD across folds |
|---|---|---|---|---|
| CatBoost | isotonic_cell | 0.8299 | 0.8121 | 0.0028 |
| XGBoost | isotonic_cell | 0.8297 | 0.8119 | 0.0029 |
| LightGBM | isotonic_cell | 0.8295 | 0.8117 | 0.0027 |
| LogReg | isotonic_cell | 0.8212 | 0.8037 | 0.0029 |
| ORDCAL | raw | 0.8137 | 0.8135 | 0.0026 |

Source: `results/tables/paper_ranking.csv`. Test values are means over 3 seeds × 5 folds. The standard deviation is across the 15 folds.

Ranked on validation, ORDCAL is last. Ranked on test, it is first on AUROC. The two rankings disagree because the validation numbers for the baselines are inflated by the calibrator fitting on the rows it scores. The inflation is 0.014 to 0.020 AUROC for the isotonic_cell state (Section 4.2). ORDCAL's validation number is not inflated, so it appears lower.

The test lead of ORDCAL is small. It is 0.0014 over CatBoost and 0.0018 over LightGBM, both below the fold-to-fold SD of about 0.0027. The per-seed non-inferiority comparison against LightGBM (E1) passes in all three seeds, with differences of +0.0016 to +0.0019 and bootstrap intervals that exclude zero. E1 tests non-inferiority, so this result shows that ORDCAL is not meaningfully worse on AUROC. It does not show that ORDCAL is better.

We do not claim that ORDCAL ranks first on discrimination. The paper's claim is narrower: the ranking changes when the evaluation is clean, and a sizable part of the validation advantage of the baselines comes from the in-sample calibration.

### Calibration endpoint and comparator dependence

Endpoint E2 compares the worst-group ECE (GECE) of ORDCAL with that of a baseline comparator. E2 passes in all three seeds. ORDCAL GECE ranges from 0.0057 to 0.0068. The comparator GECE ranges from 0.0108 to 0.0131 (`results/endpoints.json`).

The comparator choice affects this result. The comparator for each seed is the baseline with the lowest GECE on internal validation after state selection. For baselines this GECE is computed in-sample, and the isotonic_cell state wins in 60 of 60 baseline folds for that reason. The B2 table shows what the comparator choice hides (`results/tables/paper_b2_states.csv`, pooled out-of-fold, mean of 3 seeds):

| Model | isotonic_cell | isotonic_global | raw |
|---|---|---|---|
| CatBoost | 0.0128 | 0.0042 | 0.0042 |
| LightGBM | 0.0122 | 0.0038 | 0.0048 |
| XGBoost | 0.0117 | 0.0043 | 0.0042 |
| LogReg | 0.0121 | 0.0213 | 0.0248 |
| ORDCAL (raw) | 0.0064 | | |

For tree models, isotonic_cell has the worst GECE of the three states, and the untouched raw model or isotonic_global has a lower GECE than ORDCAL. Passing E2 therefore depends on which baseline state is used as the comparator. We report E2 as defined in the protocol, and we do not claim that ORDCAL gives the best calibration among the methods tested. The honest reading is that post-hoc calibration by cell, chosen on in-sample validation, makes baseline GECE worse on test, and that the E2 margin is partly a result of this choice.
