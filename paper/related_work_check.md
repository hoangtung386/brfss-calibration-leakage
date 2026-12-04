# Related work: citation check (updated 2026-12-04)

Rule: each citation needs a DOI (or arXiv ID). Its metadata must be returned by a public API (Crossref JSON for DOIs, the arXiv abstract page or API for arXiv IDs), confirming title, authors, year and venue. A sentence whose source cannot be confirmed is deleted.

"Claim level" says how far the sentence's content was checked:
- **abstract**: the abstract text was read and supports the sentence.
- **title**: only the metadata was read. The sentence is consistent with the title but the content was not checked.
- **full text**: the full text was read (Europe PMC).

## Sentences in §2 and their sources

| Sentence (manuscript §2 unless noted) | Citation | DOI / arXiv | API metadata | Claim level |
|---|---|---|---|---|
| Leakage is information the model should not have at prediction time | Kaufman, Rosset, Perlich, Stitelman (2012), Leakage in data mining, ACM TKDD | 10.1145/2382577.2382579 | yes (Crossref) | abstract |
| Leakage in 17 fields, eight leakage types | Kapoor, Narayanan (2022), Leakage and the Reproducibility Crisis in ML-based Science | arXiv:2207.07048 | yes (arXiv) | abstract |
| Selection bias when genes are selected before cross-validation | Ambroise, McLachlan (2002), PNAS | 10.1073/pnas.102102699 | yes (Crossref) | title |
| Cross-validation error is biased when it is also used for model selection | Varma, Simon (2006), BMC Bioinformatics | 10.1186/1471-2105-7-91 | yes (Crossref) | title |
| Internal validation procedures for logistic regression | Steyerberg, Harrell, Borsboom et al. (2001), J Clin Epidemiol | 10.1016/S0895-4356(01)00341-9 | yes (Crossref) | title |
| .632+ bootstrap estimator of prediction error | Efron, Tibshirani (1997), JASA | 10.1080/01621459.1997.10474007 | yes (Crossref) | title |
| Small reported differences between classifiers can be illusory | Hand (2006), Statistical Science | 10.1214/088342306000000060 | yes (Crossref) | title |
| Isotonic regression as a standard post-hoc calibrator | Zadrozny, Elkan (2002), KDD | 10.1145/775047.775151 | yes (Crossref) | title |
| Probability calibration of supervised learners | Niculescu-Mizil, Caruana (2005), ICML | 10.1145/1102351.1102430 | yes (Crossref) | title |
| Popular recalibration methods are less calibrated than reported | Kumar, Liang, Ma (2019), Verified Uncertainty Calibration | arXiv:1909.10155 | yes (arXiv) | abstract |
| Calibration hierarchy for risk models | Van Calster, Nieboer, Vergouwe, De Cock, Pencina, Steyerberg (2016), J Clin Epidemiol | 10.1016/j.jclinepi.2015.12.005 | yes (Crossref) | title |
| Minimum 200 with and 200 without the event for a precise calibration curve | Van Calster et al. (2019), BMC Medicine, citing Van Calster et al. (2016) | 10.1186/s12916-019-1466-7 | yes (Crossref) | full text (Europe PMC, PMC6912996): "a minimum of 200 patients with and 200 patients without the event has been suggested [4]", where [4] is the 2016 paper |
| Calibration of GBDT and tabular foundation models in clinical prediction | Zia, Muzaffar, Jbara (2026), Artificial Intelligence in Health | 10.36922/AIH026320111 | yes (Crossref) | abstract |
| Binned ECE bias depends on evaluation size; equal-mass bins less biased | Roelofs, Cain, Shlens (2020), Mitigating Bias in Calibration Error Estimation | arXiv:2012.08668 | yes (arXiv) | abstract |
| Binned ECE used for neural-network miscalibration | Guo, Pleiss, Sun (2017), On Calibration of Modern Neural Networks | arXiv:1706.04599 | yes (arXiv) | title |
| Alternative calibration measures | Nixon, Dusenberry, Jerfel (2019), Measuring Calibration in Deep Learning | arXiv:1904.01685 | yes (arXiv) | title |
| Multicalibration: calibration on identifiable subpopulations | Hébert-Johnson, Kim, Reingold (2017), arXiv title "Calibration for the (Computationally-Identifiable) Masses" | arXiv:1711.08513 | yes (arXiv) | abstract |
| Fair ML for clinical risk prediction across subgroups | Pfohl, Foryciarz, Shah (2021), J Biomed Inform | 10.1016/j.jbi.2020.103621 | yes (Crossref) | title |
| Xie et al. (2019): eight models on 2014 BRFSS, AUC 0.718 to 0.795 | Xie, Nikolayeva, Luo, Li (2019), Prev Chronic Dis 16:190109 | 10.5888/pcd16.190109 | yes (Crossref); AUC range from the CDC page | title; AUC range from the CDC page |
| Survey-based ML for diabetes using BRFSS 2015 and 2021 indicators | Brown, Lu (2025), Lecture Notes on Data Engineering and Communications Technologies | 10.1007/978-3-031-80817-3_7 | yes (Crossref) | title. The BRFSS 2015/2021 detail comes from a local summary of the paper, not the full text. |
| ML on US adults' diabetes risk determinants | Majcherek, Ciesielski, Sobczak (2025), PLOS ONE | 10.1371/journal.pone.0328655 | yes (Crossref) | abstract |
| LR vs ML for diabetes on BRFSS | Zhang (2025), Applied and Computational Engineering | 10.54254/2755-2721/2025.ld28522 | yes (Crossref); "BRFSS" in the title from OpenAlex | title |
| UCI dataset citation (§2, §3.1, Data availability) | CDC Diabetes Health Indicators, UCI ML Repository (dataset 891) | 10.24432/C53919 | UCI dataset page opened (not an API) | page |

Total: 22 papers with a DOI or arXiv ID, each confirmed by API metadata.

## Checked and not cited

These were verified but no sentence in the paper needs them, or the claim could not be made with a source:

- Poldrack et al. (2020), JAMA Psychiatry, 10.1001/jamapsychiatry.2019.3671: metadata confirmed, not cited (no abstract read; no sentence needed it).
- McCullagh (1980), J R Stat Soc B, 10.1111/j.2517-6161.1980.tb01109.x: metadata confirmed; it covers ordinal regression, not the thermometer encoding used by ORDCAL. Not cited.
- Frank and Hall (2001), ECML, 10.1007/3-540-44795-4_13: metadata confirmed; covers ordinal targets, not ordinal inputs. Not cited.
- Davis, Greevy, Lasko (2020), J Biomed Inform, 10.1016/j.jbi.2020.103611: metadata confirmed; calibration drift over time, not used.
- Kapoor and Narayanan's Patterns version (10.1016/j.patter.2023.100804): not used; the arXiv version is cited.
- Local reference files in `references/markdown/` with no DOI, such as the 2025 Islam, Nguyen and Khokhar papers and the 2026 Ali and Nugraha papers: not cited, because no DOI was confirmed.

## Removed or wrong attempts

- Steyerberg 2001 with DOI `10.1016/S0895-4356(00)00314-0` (a guessed DOI): Crossref returned a different paper (Bender and Lange). Replaced with the verified DOI above.
- Efron 1983 with DOI `10.1080/01621459.1983.10477029` (a guessed DOI): Crossref returned a different paper (Dykstra). Not cited.
- Thermometer or ordinal input encoding: no source with a verified DOI was found. The method description in §3.3 is a design statement, not a literature claim, so no citation is needed.
- Vickers et al. (2016), JCO, Vaicenavicius et al. (arXiv:1902.06977) and arXiv:2604.04199: earlier candidates. Not cited; their authors or claims were not confirmed.

## Open issues

1. The 200/200 rule's original text is in the 2016 Van Calster paper. The 2016 paper was not readable in full, so the manuscript cites it as "suggested by Van Calster et al., 2016, and cited in Van Calster et al., 2019". Confirm on the PDF.
2. Most claims are checked against the title only (see the table). Before submission, read the abstract or full text of each title-level source.
3. Brown and Lu (2025): the BRFSS 2015/2021 detail needs a check against the full text.
4. The UCI record links to the BRFSS annual 2014 page; the manuscript does not state a survey year (§3.1).
5. Target count: 22 papers, within the 20 to 30 target. The time budget was not used in full; the search stopped once the verified count reached the target.
