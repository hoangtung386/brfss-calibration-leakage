Dear Editor,

Declarations are provided in this letter; they can be moved into the manuscript if the editorial system requires it.

I submit the manuscript "Duplicate and calibration artifacts exceed model differences in a BRFSS diabetes risk benchmark" for consideration in the Journal of Medical Systems.

The paper measures two evaluation artifacts in a public diabetes risk benchmark: exact duplicate records that cross the training and test split, and a calibrator scored on the same rows it was fitted to. On the CDC Diabetes Health Indicators data (229,474 rows after deduplication), each artifact changes held-out AUROC by about 0.014. That is more than the 0.001 to 0.002 spread among five models: logistic regression, LightGBM, XGBoost, CatBoost, and an additive network (ORDCAL). Each configuration was frozen before any test row was read. The paper reports a leakage audit, a calibration inflation analysis with a half-sample control, and calibration slopes by age band.

The work fits the journal's scope. It concerns how risk prediction models for a common chronic disease are built and evaluated before a health information system uses them. The issues studied here, duplicate leakage and in-sample calibration, apply to any such system that scores patients with a model fitted on survey or registry data, and they are easy to miss because the usual summary metrics do not reveal them. The recommendations address evaluation practice: remove duplicates before splitting, report in-sample calibration separately from held-out calibration, and report subgroup slopes with counts. The subgroup results show that the baseline calibration slope for ages 18 to 34 is 0.34 to 0.40, against about 1.0 for the additive network.

The manuscript has not been submitted to, and is not under consideration at, any other journal or venue. I am the sole author.

Data and code availability: the data are the CDC Diabetes Health Indicators file, available from the UCI Machine Learning Repository (dataset 891, https://doi.org/10.24432/C53919). The analysis code, the frozen configuration records, and the result tables are available from the corresponding author on reasonable request. Reproduction steps are documented alongside the study materials.

The author declares no competing interests. This research received no external funding.

Thank you for considering the manuscript.

Sincerely,

Tung H. V. Le
Hanoi University of Science and Technology, Hanoi, Vietnam
Tung.LVH251239E@sis.hust.edu.vn

## Declarations

**Ethics approval.** Not applicable. The study uses de-identified, public-use survey data; no ethics approval was required.

**Consent to participate.** Not applicable.

**Competing interests.** The author declares no competing interests.

**Funding.** This research received no external funding.

**Author contributions.** Tung H. V. Le: conceptualization, methodology, software, formal analysis, writing.
