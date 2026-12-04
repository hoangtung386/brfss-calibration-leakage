# Journal options: status check (2026-12-04)

Sources for the APC and open-access fields: the OpenAlex source API (`https://api.openalex.org/sources/issn:<ISSN>`) and the DOAJ search API (`https://doaj.org/api/search/journals/issn:<ISSN>`), both queried on 2026-12-04. The publisher author-guideline pages could not be read: the Springer page redirects to a login server (HTTP 303) and the Taylor & Francis pages return HTTP 403.

Journals that charge an APC for every article are excluded. Journals that only offer an optional APC (Open Choice) are kept only if the subscription route is available at submission.

## Results

| Order | Journal | ISSN | Publisher | Fully OA | In DOAJ | Listed APC (USD) | Decision |
|---|---|---|---|---|---|---|---|
| 1 | Journal of Medical Systems | 0148-5598 | Springer | No | No | 4,990 (Open Choice, optional) | Submit here first, on the subscription route. |
| 2 | Journal of Healthcare Informatics Research | 2509-498X | Springer | No | No | 3,490 (Open Choice, optional) | Fallback 1, same condition. |
| 3 | Informatics for Health and Social Care | 1753-8157 | Taylor & Francis | No | No | None listed | Fallback 2. APC status not confirmed by the API. |
| 4 | Journal of Applied Statistics | 0266-4763 | Taylor & Francis | No | No | None listed | Fallback 3. Checked with the same APIs; APC status not confirmed. |
| — | Health Informatics Journal | 1460-4582 | SAGE | Yes | Yes | 2,000 (required) | Excluded. The APC is required for every article. |

## Not verified

For each journal, the following three items are still unverified because the author-guideline pages could not be read:

1. Word limit and figure and table limit.
2. Reference style.
3. Confirmation that the subscription route is open to this article type.

Do not format the manuscript for any journal until the author chooses one.

## Condition at submission

When the submission system asks for the publication route, choose the subscription route and decline Open Choice. If the system offers only the open-access route, withdraw the submission and do not continue with it.

## Notes

- Journal of Medical Systems describes its scope as health information systems built, evaluated, governed and used in clinical settings. The paper's evaluation focus fits that description only loosely.
- No format work has been done.
