# Holdout 3: authoring notes (blind, 2026-12-11)

**Method.** Written blind. I did not read audit/, archive/, scripts/, data/, questions.json, holdout-questions.json, run_eval.cjs, RESULTS.md, AUTHORING_NOTES.md or HOLDOUT_NOTES.md. I read holdout2-questions.json and HOLDOUT2_NOTES.md only for the JSON shape, labels and requirement ids. The set has 144 questions, ids h401–h544, built by a generator that asserts every API-based gold against the fetched rows. No question repeats a holdout-2 question text or its (category, origin, destination, program, courses) tuple. 61 (42%) are marked hard: hyphen, slash or lowercase codes, negation, a second college named, a target course named, mixed-status transcripts, unsupported majors that share words with supported ones, year-like course numbers, and abbreviations.

**Sources** (all fetched 2026-12-11, ≥1.3 s between requests to the same host, no auth):
- **USF equivalency API** (`/api/proxy/course-equivalencies/search`, ids from `/api/proxy/universities`: SF 38, FSCJ 30, BC 25, VC 29, MDC 21; USF 1). 40 prefixes × 5 colleges, all pages, plus FSCJ `ABC` for the fake-code item.
- **UF:** the Warrington matrix and admissions page; the CISE page; the CLAS prospective-students page; the numbering sentence at catalog.ufl.edu/UGRD/admission/; UF credits from catalog.ufl.edu/search.
- **USF:** the major-requirements page.
- **College 2026-27 catalogs**, rendered in local headless Chrome (Playwright):
  - Broward and Valencia: per-prefix pages.
  - Santa Fe: acalog search, then preview_course pages (catoid=28).
  - FSCJ: catalog.fscj.edu course search (its home page reads "2026-27 College Catalog").
- **Miami Dade:** mdc.curricunet.com serves a Cloudflare Turnstile challenge, so I did not try to get past it. There are no MDC credit_gap or not_listed items, and MDC program items rest on official requirement pages only.

**Conventions.** These follow holdout 2:
- `requirements` is set only for program_status.
- elective_only `targets` = the USF pseudo code.
- `credit_delta` = UF credits minus college credits, per course. All credit_gap items are +1 per course (UF 4 vs college 3 for ECO/ACG).
- A lecture without its lab, x001 without x011, and MAC 1140 without MAC 1114 count as `partial`. COP3502C is always `unmapped`.
- A C suffix matches the USF page's code (COP 2360C ≈ COP 2360).
- MAC 2311 meets Warrington's "MAC 2233 OR MAC 2311", and MAC 2312 meets UF Bio BA's "or higher MAC course".
- No new abstain reason: `unknown_course` is reused from holdout 2 (h542–h544).
- I used no USF CS in_progress statuses, because the USF page says CS "Requirements must be fully complete and cannot be in progress."

**Ambiguities I avoided:**
- **Valencia's 2026-27 catalog** has no ACG 2001/2011, no MAC 1147 and only combined-lab PHY/CHM/BSC (PHY 2048C, CHM 1045C, BSC 1010C), so no VC item depends on a separate lab or on those courses.
- **Course codes that differ between sources:**
  - The matrix lists Valencia "ACG 2071" while the VC catalog has ACG 2071C, so I used no VC ACG 2071 for UF.
  - The matrix lists FSCJ "CGS 1100" while the FSCJ catalog has CGS 1100C, so I used no FSCJ CGS for UF.
- **Santa Fe ACG 2001 alone:** the API maps it to ACG2021, but the USF page needs x001 AND x011, so I did not use it.
- **Same-numbered lower-level courses at UF:** Broward CHM 1045/1046 are used only for USF (the page's "CHM x045"), never for UF Bio.
- **Credit differences in the other direction:** BC MAC 2311/2312/2313 are 5 cr and BC PHY 2048 is 4 cr against UF's 4 and 3, so they are not used as UF direct items.
- **CLAS CS PHY 2054 timing:** the CLAS page itself explains the Fall-2026 change, so I wrote no catalog_year item about it.
- **Conflicts:** only rows that are ACTIVE, have no end_date and started before today count. Same-target duplicates (e.g. VC CHM1046 ×6) are not treated as conflicts.

**Official page vs the example file's requirement ids.** The gold follows the official pages.
- **USF CS** lists 4 prereqs, so the gold has 4 keys (COP2510, MAC2311, MAC2312, PHY2048). No PHY2049 key: the page has no Physics II, so BC PHY 2049+L gives `PHY2048: none` (h477).
- **USF Biology** lists 6 prereqs. Key BIO_STAT_CALC2 = the 6th ("Organic Chemistry I, Physics I, Calculus II, or Statistics"). The page's "Calculus I (MAC X241, MAC x311, or MAC x281)" keeps the example key MAC2241_CALC1.
- **USF accounting/finance keys** (ACG2021…STA2023) map one-to-one to the page's 7 groups.
- **Course-level vs program-level:** VC CGS 1570, SF/BC CGS 1570 and similar courses with no USF course equivalent can still meet USF's "CGS x570" at program level. I avoided putting both readings in one question.
