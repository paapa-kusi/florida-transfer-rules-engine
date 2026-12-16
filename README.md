# Florida Transfer Pathway Auditor

Pick a Florida state college, a university and a major, list 1–8 courses, and get a deterministic audit in milliseconds: which university requirements your courses meet, how multi-course bundles are progressing, where credit hours fall short, and what is still needed. Every answer cites the official page it came from. The page opens already showing a real audit (FSCJ → UF Business), with no clicks.

No model decides anything. A small deterministic engine (`audit/engine.js`) computes status, bundle progress and credit-hour difference from cited records. There is no free-text question box: every version of it gave wrong "yes" answers in review, so it was removed.

## Try it

```sh
open audit/index.html          # works from disk, no server
node --test audit/engine.test.cjs
python3 scripts/validate_data.py
node audit/browser.test.cjs    # needs: npm ci --prefix .github/ci/browser --ignore-scripts
```

## What it covers

| | |
| --- | --- |
| Sending colleges | Santa Fe College, Florida State College at Jacksonville, Broward College, Valencia College, Miami Dade College |
| Universities | UF (Warrington Business, CISE Computer Science, CLAS Computer Science, CLAS Biology BS/BA), USF (Accounting, Finance, Computer Science, Biology) |
| Hard cases | Two-course bundles (Broward `ACG 2001 + ACG 2011 → UF ACG 2021`), credit-hour gaps (FSCJ 3-credit `ACG 2021` vs UF's 4), explicit "no equivalent" records, generic elective-only credit kept separate from real course equivalents |

Only combinations with published backing data are offered in the menus. UCF is not offered: the only UCF data collected so far is a list of named Valencia course matches, with no program requirements, credit hours or effective dates. Measured counts (from `python3 scripts/validate_data.py`, which also fails CI if a row lacks an `https` source URL on one of the official sites it lists, or a real observation date that is not in the future; it does not re-read the pages):

<!-- counts:start -->
Run `python3 scripts/validate_data.py` for the current numbers. At the last build: 22,029 equivalency records (including 709 statewide-numbering rule rows for UF and USF programs, and 40 UF Warrington tracking cells) across 10 college→university routes; 7,518 elective-credit-only records; 11,879 explicit no-equivalent records. There are 1,770 distinct direct course mappings: 1,467 listed outright in the USF lookup or the UF Warrington matrix, 8 codes named in full on a program page, 205 derived from the published statewide-numbering rule, 9 that rest only on an option the audit doubts, and 81 that assume a "C"-suffix course matches. The last two groups are never counted as met and do not count toward the 1,500 bar, which leaves 1,680.
<!-- counts:end -->

## Where the data comes from

| Source | What we take | Script |
| --- | --- | --- |
| USF public equivalency lookup (`robots.txt` allows all; polite rate limit) | The college→USF records the public lookup returned for the five colleges when read on the date each row shows (the lookup has grown in places since, so this may be incomplete), including explicit "Reviewed by USF — no equivalent course" and generic elective targets | `scripts/ingest_usf.py` |
| UF Warrington tracking-course matrix | Per-college equivalents for the UF business prerequisites, including bundles | `scripts/ingest_uf_warrington.py` |
| UF Undergraduate Catalog, "Admission": same prefix and last three digits at a Florida public college means equivalent | Applied to UF CISE and CLAS requirement courses, and to Warrington options its matrix has no column for (such as MAC 2311), for codes in the college's current catalog or in its USF lookup history. A course is only suggested for registration if the current catalog lists it. Combined lecture+lab matches are flagged *inferred* | `scripts/derive_uf_rule_rows.py` |
| USF selective-major page: prerequisites listed in statewide-numbering "x" notation (ACG x021, ACG x001 AND ACG x011) | The same prefix + last-three-digits rule applied to the USF prerequisites written that way; codes the page names in full (CS programming courses, MAC 2230) match only themselves (program-scoped rows; the lookup's own row still decides how a course *posts*, e.g. Broward ACG 2001 alone posts as elective credit but counts toward the Financial Accounting prerequisite only together with ACG 2011); college "C"-suffix variants flagged *inferred* | `scripts/derive_uf_rule_rows.py` |
| Each college's own course catalog (Broward CourseLeaf, Valencia, Santa Fe Acalog, FSCJ Coursedog, Miami Dade curricunet) | Which course codes exist, and which courses may be suggested for registration. FSCJ's list is read from inside its catalog page in headless Chrome (its API refuses direct calls); no tokens or cookies are used | `scripts/ingest_catalog_codes.py`, `scripts/catalog_codes_browser.mjs` → `data/courses/college-catalog-codes.json` |
| UF CISE / CLAS / Warrington, USF admission pages and FLVC Common Prerequisites pages | Required courses, minimum grades, GPA, UF/USF catalog credit hours, application conditions | `data/requirements/*.json`, `data/courses/*.json` |

`python3 scripts/build_audit_data.py` compiles these into `audit/data/*.js` (the bundle the page loads).

## Known limitations

- **Credit hours** are shown only when the sending course's credits were verified in the college's own catalog (`data/courses/college-credit-checks.json`: 125 of 151 checked courses verified, 26 not found). The USF lookup's credit column proved unreliable (many 4–5 credit courses listed as 3), so it is never used for a credit-gap warning.
- **The statewide course-numbering site (SCNS) refuses automated clients (HTTP 403, even `robots.txt`).** We did not work around it; UF coverage for CS/Biology therefore rests on UF's own published rule rather than SCNS tables.
- **Equivalency is a planning aid.** The receiving university decides credit and admission; USF calls its lookup "preliminary".
- USF's lookup carries no effective end dates for most rows. Only 2026–2027 requirement data is shipped, and another term gets no audit.
- Where two published records disagree about a course, the audit says to ask advising and does not count it.
- The menus do not read grades. Check the minimum grade shown on each requirement.
- The audit checks course matches only. GPA, grade, attempt, credit-total, test-score and AA-degree conditions are listed under "Before you apply" and are not checked. They were read on 2026-12-16 and nothing re-checks them.
- USF Biology: a few combined "C" courses are explained badly. For example, FSCJ `CHM 2045` alone shows `CHM 2045C` as an uncertain lab match, while entering `CHM 2045C` itself meets the requirement.
- USF Biology and Computer Science: the "Next" line and the cards list every prerequisite as still needed, even for a lower-level applicant who needs only some or none of them. Read "Before you apply" for your level. USF's two pages also define the levels differently, so ask advising if yours is unclear.
- The audit takes at most eight courses, so a program that needs more lecture and lab entries cannot be checked in one pass.
- Miami Dade `ACG 2001` is printed in the 2026–2028 catalog but carries a "Historical" course-record flag; confirm it is offered before you plan on it.
- Some notes on requirement cards use internal wording (data file paths, "an earlier version … was removed").
- On a phone-sized screen (390px wide) the opening credit-hour warning starts below the first screen; on short laptop screens it is partly visible.
- Colleges set their own grade conditions. Only Broward's on ACG 2001, 2011 and 2071 are recorded (`data/courses/college-conditions.json`, read as search excerpts because the catalog page refuses automated reads).

## Repository map

```
audit/      the product: index.html, engine.js, app.js, data bundle, tests
data/       cited source rows (equivalency/), requirements/, courses/, presets.json
eval/       question sets and recorded results for the removed question box
scripts/    ingest, derive, build, validate
archive/    the previous research tree (docs, benchmarks, old verifier, old UI), kept for history; tag legacy/pre-v5-2026-12-11
```

See `HANDOFF.md` for evidence, commands run and next steps. MIT licensed.
