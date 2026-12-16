# College catalog course codes (observed 2026-12-11)

`college-catalog-codes.json` lists every course code each sending college's current catalog prints. It is built by `scripts/ingest_catalog_codes.py`, which uses `scripts/catalog_codes_browser.mjs` for Santa Fe and FSCJ. Only public pages were read: no logins, no copied cookies, and at least 1.3 s between requests to one host. Codes are stored with no space, e.g. `COP2044C`. No college had a non-standard code dropped.

| College | Status | Codes | How it was read |
|---|---|---|---|
| Broward | complete | 1596 | 2026-2027 CourseLeaf HTML: 205/205 subject pages under `catalog.broward.edu/course-descriptions/` (`detail-code` spans). |
| Valencia | complete | 1422 | 2026-27 CourseLeaf HTML: 189/189 subject pages under `catalog.valenciacollege.edu/coursedescriptions/coursesoffered/`. |
| Santa Fe | complete | 1279 | 2026-2027 Acalog course list (catoid 28, active courses only), 14 pages, read in headless system Chrome. The site's own script runs before the list loads. Plain curl gets an empty 202. |
| FSCJ | complete | 1625 | Coursedog catalog at `catalog.fscj.edu/courses`. The page's own search request was paged from inside headless Chrome: 1625/1625 records. Includes non-credit and adult-ed codes (e.g. `ABX0125A`). The same API called outside the page returns 401, and that was not pursued. |
| Miami Dade | complete | 2262 | 2026-2028 catalog via the curricunet app's public JSON endpoints (`_getNavigation`, `_getPage`): 227/227 subject pages over plain HTTPS. Headless Chrome got 403 there, and that was not pursued. About 8.6 s per page on the server side. |

## Gaps and caveats

- MDC prints some courses whose record carries a "Historical" flag, e.g. ACG 2001. They are kept because the active catalog lists them.
- FSCJ uses the catalog's own filters (status Active, shown in catalog). Santa Fe uses Acalog's "only active" filter. Inactive or archived courses are not listed for either.
- Earlier holdout notes said curricunet was behind Cloudflare. Today the JSON endpoints answered plain HTTPS, so no challenge was met or bypassed. If it is blocked again, rerun with `--only miami-dade` and the status will become `unavailable`.

## Spot checks

Every code that `college-credit-checks.json` marked verified is present: Broward 30/30, Valencia 18/18, Santa Fe 31/31, FSCJ 20/20, MDC 26/26. None of its `not_found` codes appear. `MAC2331` and `STA2032` are absent at all five colleges. `COP2044C` (Machine Learning) is in Broward's COP page and in no other college's list.

Refresh with `python3 scripts/ingest_catalog_codes.py`, or `--only <college>`. A full run takes about 45 minutes, mostly because MDC is slow, so run it in the foreground or per college.
