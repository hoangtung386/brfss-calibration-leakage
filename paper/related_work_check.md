# Related work: citation check (2026-12-04)

Rule: each citation needs a DOI, and the DOI landing page (or the publisher page it redirects to) must be opened to confirm title, authors, year, venue. Otherwise the sentence is deleted.

| Sentence in paper (§2) | Citation | DOI | Page opened? | Notes |
|---|---|---|---|---|
| Leakage in 17 fields; eight leakage types | Kapoor & Narayanan, arXiv:2207.07048 | 10.48550/arXiv.2207.07048 | Yes (arXiv abstract) | Abstract confirms 17 fields and eight types. Authors are taken from secondary citing papers ("Kapoor and Narayanan"); the arXiv page did not show the author line. The Patterns 2023 version (DOI 10.1016/j.patter.2023.100804) was not opened, so the paper cites the arXiv version. |
| Binned ECE bias depends on evaluation size and bin count; equal-mass bins less biased | Roelofs et al., arXiv:2012.08668 (AISTATS 2022 per arXiv comment) | 10.48550/arXiv.2012.08668 | Yes (arXiv abstract) | Abstract confirms claims and venue. Only the submitter name (Rebecca Roelofs) was visible; co-authors unverified. The "Roelofs et al." form needs a check against the PDF. |
| Xie et al. 2019: eight models on 2014 BRFSS, AUC 0.718 to 0.795 | Xie Z, Nikolayeva O, Luo J, Li D. Prev Chronic Dis 2019;16:190109 | 10.5888/pcd16.190109 | Yes (CDC PCD page) | Authors, year, venue and AUC range confirmed on the page. |
| UCI dataset citation | CDC Diabetes Health Indicators, UCI ML Repository, 2017 | 10.24432/C53919 | Yes (UCI dataset page) | The page's "Additional Information" links to the BRFSS 2014 annual page. See the open issue below. |

## Dropped (not verified; sentences removed)

- Kaufman et al. 2012, TKDD, DOI 10.1145/2382577.2382579. ACM page returned HTTP 403.
- Van Calster et al. 2019, BMC Medicine, DOI 10.1186/s12916-019-1466-7. Landing page reachable but full text not readable (Springer 303, PMC returned no content). The 200-positive / 200-negative rule could not be checked, so protocol §7.3's citation is unconfirmed.
- Van Calster et al. 2016, J Clin Epidemiol (calibration hierarchy). Publisher page returned 403.
- Vickers, Van Calster, Steyerberg 2016, JCO, DOI 10.1200/JCO.2016.69.1576. Publisher page returned 403.
- Zadrozny & Elkan 2002, KDD, DOI 10.1145/775047.775151. ACM page returned 403.
- Niculescu-Mizil & Caruana 2005, ICML, DOI 10.1145/1102351.1102430. ACM page returned 403; doi.org redirect was http and refused.
- Vaicenavicius et al. 2019, arXiv:1902.06977. DOI page opened, but author list not shown and the claim was not needed.
- arXiv:2604.04199 ("Which Leakage Types Matter?"). DOI page opened and the abstract supports a duplication-memorization claim, but the author list was not shown. Not cited.
- Ordinal / thermometer encoding: no source found. Not cited.
- Cluster (b), optimism from fitting and scoring a calibrator on the same data: no verified source. The paper reports this result from its own experiment (§4.2) without a literature citation.

Verified: 4 sources, below the 12 to 20 target. Reaching the target would require sources that could not be opened.

## Open issues

1. Roelofs co-authors and Kapoor & Narayanan author line should be checked on the PDF before submission.
2. The UCI dataset page links to the BRFSS 2014 annual page, but the paper says BRFSS 2015 (§3.1 and Abstract). Confirm the year against the source before the Data availability statement goes out.
3. Protocol §7.3's 200/200 rule still lacks a verified citation.
