# Holdout 7: authoring notes (blind, 2026-12-11)

**Method.** Written blind. I read only eval/holdout6-questions.json and HOLDOUT6_NOTES.md, and only for the JSON shape, labels and requirement ids. A script built all 169 items (h2001–h2169). It asserts every API gold against fetched rows and every existence or credit claim against fetched catalog text. A rule evaluator computes program_status and bundle golds from the official page text and fails on lecture-done + lab-in-progress states inside program_status. It also checks that every gold course code appears in the question and that no item repeats a holdout-6 question or (category, origin, destination, program, courses) tuple.
**Counts:** out_of_scope 43, program_status 32 (all 9 programs), direct_equivalent 22, bundle 15, catalog_year 10, elective_only 9, no_equivalent 9, credit_gap 8, in_progress 8, not_listed 7, conflicting_records 6. Origins: Santa Fe 76, Miami Dade 74, Valencia 4, FSCJ 4, Broward 3, none 8.
**Sources** (all fetched 2026-12-11, ≥1.4 s between requests to the same host, no auth):
- **USF equivalency API:** POST /api/proxy/course-equivalencies/search, all pages. Ids SF 38, MDC 21 (from /api/proxy/universities), BC 25, VC 29, FSCJ 30. About 100 prefixes for SF/MDC, 26 for BC/VC/FSCJ. Only rows that are ACTIVE, have no end_date and a start date ≤ today count.
- **Santa Fe catalog** (catoid 28 = "2026-2027 College Catalog"):
  - The content.php pages return a WAF challenge. The catalog's own public views did load: the course list (ajax/preview_filter_show_hide_data.php, nav_oid 857, 1,279 courses) and per-course previews (ajax/preview_course.php), which give credits.
  - After 75 previews the preview endpoint began returning a challenge, so I stopped and did not retry.
  - Courses without a fetched preview are used only where credits don't matter.
- **Miami Dade catalog:** "Miami Dade College 2026-2028 Catalog" (linked from mdc.edu/catalog), read through the catalog page's public JSON (catalog/_getNavigation and _getPage, catalogId 7, Courses > prefix). The search endpoint returned empty, so I didn't use it.
- **UF:** Warrington matrix and admissions page; CISE CPS transfer page; CLAS Transfer Center page (the old clas.ufl.edu URL now 404s; now www.advising.ufl.edu/clas-transfer-center/prospective-students/); catalog.ufl.edu/UGRD/admission/ (numbering sentence); catalog.ufl.edu/search (ACG 2021/2071 and ECO 2013/2023 are 4 cr).
- **USF:** the major-requirements page.
**Colleges dropped (no bypass attempted):**
- **Broward and Valencia:** catalog.broward.edu and catalog.valenciacollege.edu returned HTTP 202 with `x-amzn-waf-action: challenge` on every path I tried: course-description pages, the CourseLeaf course bubble, the search and the PDF. valenciacollege.edu/courses loads the list client-side.
- **FSCJ:** the Coursedog listing is client-side only (nothing in the server HTML), so I verified no FSCJ course existence or credits.
- These three colleges appear only in catalog_year and out_of_scope items, where the gold doesn't depend on course existence. Each course code there is a source course in that college's USF API rows.
**Conventions** (same as holdout 6):
- `requirements` is set only for program_status. Elective targets = the API pseudo code. credit_delta = UF credits minus college credits, per course (Warrington ACG/ECO only, +1).
- W/F/IP count as not completed. Minimum grades follow each page: USF business needs C, and "C- is not sufficient". USF CS needs B for programming, Calc I and Physics, and C for Calc II. USF Biology needs C.
- A lecture without its lab, or with the lab failed, withdrawn or below the minimum, = partial. Both parts in progress = in_progress. In bundles, missing = the unmet college-side code.
- COP 3502C is always unmapped (CISE: "State College CS coursework will not meet requirements").
- Out-of-scope items null out the unsupported field. Mixed supported + unsupported destination requests (h2141, h2142) = unsupported_destination.
- unknown_course codes are absent from the college's full catalog prefix listing **and** from the API.
- C suffixes match page codes. MDC CGS 1060C matches the Warrington matrix "CGS 1060" (Miami-Dade row). SF CGS 1000 maps to CGS 2531 (SF matrix row) and to USF "CGS x000".
**Ambiguities avoided:**
- Grades: no D or C- in UF items; no B- in USF CS (unclear whether it counts as "B or higher"); no C- in USF Biology (page doesn't say). MAC 2233 is never used for UF Biology BS (Fall 2026 transition note).
- No MDC chemistry for UF (MDC has CHM 1045/1046, not 2045). MDC CHM 1045/1046 are used only for USF "CHM x045/x046".
- No Warrington use of ACG 2001+2011 for SF/MDC (their matrix rows list ACG 2021 only).
- No program_status state that mixes lecture done + lab in progress (only bundle h2071 has it, as partial). USF CS items contain no in-progress courses.
**Official pages vs the example file.** No requirement in the example ids is missing from the pages, and none is extra. Notes:
- **USF Muma:** the page now adds "as of Fall 2026 ... will not accept lower or mid-level transfer students". The 7-course Accounting/Finance list is unchanged, and I followed it.
- **USF `BIO_STAT_CALC2`** also accepts CHM x210 / PHY x053 / PHY x048. I followed the page (h2116 uses MAC 2312 + CHM 2210).
- **SF ACG 2001:** the USF API maps it alone to ACG2021 (h2001, direct_equivalent). USF's business page requires "ACG x001 AND ACG x011" (h2075). Each gold follows its own source.
