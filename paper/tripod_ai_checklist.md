# TRIPOD+AI checklist for the manuscript (draft, 2026-12-04)

Reference: Collins GS et al. TRIPOD+AI statement. BMJ 2024;385:e078378. The 27-item structure and grouping below come from a secondary summary (CASRAI guide, https://casrai.org/guides/tripod-ai). The official supplement PDF (https://www.tripod-statement.org/wp-content/uploads/2024/04/TRIPODAI-Supplement.pdf) could not be parsed by the tool used here. Item wording is paraphrased, and sub-items (a, b, c) must be checked against the official PDF before submission.

Study type: prediction-model development with internal validation only (five-fold cross-validation, three seeds). No external validation, no model updating. Items that apply only to external validation or updating are marked "not applicable".

Status key: **Done** = reported in the manuscript. **Partial** = some content present, gap noted. **Missing** = needed, not yet written. **N/A** = not applicable to this design.

| Item | Topic (paraphrased) | Status | Where in manuscript | Action needed |
|---|---|---|---|---|
| 1 | Title identifies a prediction model study and its design | Partial | Title | Title says "benchmark" and "evaluation artifacts" but does not say "prediction model development with internal validation". See the cover page proposal. |
| 2 | Structured abstract (13 elements) | Partial | Abstract | Check each of the 13 elements. Abstract reports AUROC and GECE but not all metrics have 95% CIs. |
| 3a–3c | Background: clinical context, intended use, existing models | Partial | §1, §2 | §2 cites one BRFSS benchmark (Xie 2019). Intended clinical use is not stated. |
| 4 | Objectives | Done | §1 | None. |
| 5a–5b | Data source, setting, dates | Partial | §3.1 | CDC Diabetes Health Indicators file (UCI 891, DOI cited). Survey year not stated: the UCI record links to the BRFSS annual file (§3.1). |
| 6a–6c | Participants: eligibility, recruitment | Partial | §3.1 | Eligibility is whatever the survey covers. State it explicitly, and state that the data are secondary and not a clinical cohort. |
| 7a–7c | Outcome definition and measurement | Done | §3.1 | Label 1 = diabetes or prediabetes, 0 = no diabetes (variables.csv row 3; UCI DOI 10.24432/C53919). Outcome is self-reported survey data. |
| 7b | Blinding of outcome assessment | N/A | — | Survey outcome, no clinician assessment. State this in one line. |
| 8a–8c | Predictors: definition, timing, measurement | Partial | §3.1 | 21 features listed by count only. Add the feature list (or point to dataset/variables.csv) and state that all are measured at survey time. |
| 9a–9c | Data preparation and handling, including class imbalance | Partial | §3.1, §3.2 | Exact deduplication before splitting is in §4.1. Preprocessing for ordinal variables (thermometer encoding) is in §3.3. State whether class weights or resampling were used (positive rate 15.3% after dedup); not stated yet. |
| 10 | Sample size justification | Missing | — | No formal sample-size calculation. State the dataset size, and that the subgroup rule (200 positives, 200 negatives, protocol §7.3) is the only size criterion. |
| 11 | Missing data | Done | §3.1 | "The file has no missing values." |
| 12a–12g | Model development: architecture, tuning, internal validation, metrics | Done | §3.2–§3.5 | Check 12f: state the internal validation method (five-fold outer CV, 20% inner validation). Done in §3.2. |
| 13a–13b | Model development details (exact wording to check against the official PDF) | Partial | §3.3 | Not checked item by item. Confirm against the official checklist. |
| 14 | Model specification / final model | Partial | §3.3, configs/models/*.yaml | Give the frozen hyperparameters in a supplement table or point to results/selection/. |
| 15 | Model output and how to apply | Partial | §3.3 | Executable artifacts are not provided. State the access route (code and frozen predictions, see Item 18e). |
| 16 | Performance measures (discrimination, calibration, clinical utility) | Done | §3.6, §4.3–§4.5 | Decision curve analysis is in results/figures/decision_curve.png; check whether it appears in the text. |
| 17 | Model updating | N/A | — | No updating. |
| 18a–18f | Open science: funding, COI, protocol availability, data and code availability | Missing | Cover page (to draft) | Funding, COI, data availability and code availability are not yet written. Protocol is in repo (docs/protocol.md) and is not registered. Item 18e requires a persistent identifier for code. Decision on publishing code: pending owner. |
| 19 | Patient and public involvement | Missing | — | State "No patient or public involvement (secondary survey data)" if correct. |
| 20a–20c | Participant flow | Partial | §3.1, §4.1 | Counts are in text (253,680 → 229,474). No flow diagram. |
| 21 | Comparison of development and validation populations | N/A | — | No separate validation population. |
| 22a–22b | Model development results: specification, coefficients | Partial | §4.3 | ML models: give the hyperparameters chosen per seed (results/selection/). |
| 23a–23b | Performance with 95% CIs; subgroup performance | Partial | §4.4, §4.5 | CIs for endpoints are in §4.4. Subgroup calibration in §4.5 has no CIs for slopes. State this as a limitation. |
| 24 | Performance in validation population | N/A | — | No external validation. |
| 25 | Interpretation in context of existing evidence | Partial | §5, §2 | Related work is short (four sources). See paper/related_work_check.md. |
| 26 | Limitations and biases | Done | §6 | Four required limitations present. Check against the final text. |
| 27a–27c | Usability and deployment | N/A (state) | — | Not a deployment study. State this in one sentence in Discussion. |

## Missing before submission

1. Items 18a–18f: funding, COI, data and code availability (cover page).
2. Item 19: patient and public involvement statement.
3. Item 10: sample-size statement.
4. Item 13: class imbalance handling.
5. Item 20: participant flow (text or figure).
6. Item 1: title wording.
