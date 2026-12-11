# Holdout 4: authoring notes (blind, 2026-12-11)

**Method.** Written blind. I read only eval/holdout3-questions.json and HOLDOUT3_NOTES.md, and only for the JSON shape, labels and requirement ids. The set has 153 questions, ids h601–h753, built by a script that asserts every API-based gold against the fetched rows and every credit/existence claim against the fetched catalog text. No question repeats a holdout-3 question text or its (category, origin, destination, program, courses) tuple.
**Counts:** out_of_scope 41, program_status 24, direct_equivalent 17, catalog_year 13, bundle 11, elective_only 9, no_equivalent 9, credit_gap 9, not_listed 7, in_progress 7, conflicting_records 6.

**Sources** (all fetched 2026-12-11, ≥1.3 s between requests to the same host, no auth):
- **USF equivalency API** (POST /api/proxy/course-equivalencies/search, all pages). College ids: SF 38, FSCJ 30, BC 25, VC 29, MDC 21; USF is 1. 41 prefixes × 5 colleges. Only rows that are ACTIVE, have no end_date and a start date ≤ today count.
- **UF:** the Warrington matrix and admissions page; the CISE CPS page; the CLAS prospective-students page; the numbering sentence at catalog.ufl.edu/UGRD/admission/; UF credits from catalog.ufl.edu/search (ACG 2021/2071 and ECO 2013/2023 are 4 cr; STA 2023, MAC 2233 and CGS 2531 are 3; MAC 2311/2312/2313 are 4).
- **USF:** the major-requirements page.
- **College 2026-27 catalogs:**
  - Broward and Valencia: per-prefix pages, fetched with curl.
  - Santa Fe: acalog exact search, then the preview_course page (catoid 28), in local headless Chrome.
  - FSCJ: the Coursedog course search at catalog.fscj.edu/courses, in headless Chrome.
  - Miami Dade: no catalog reached (mdc.edu/academics/catalog/ returns 404, and curricunet is behind Cloudflare, which I did not try to get past). MDC has no credit_gap, not_listed or unknown_course items. MDC API items rest on the API row alone.

**Conventions.** These follow holdout 3: `requirements` is set only for program_status; elective targets = the USF pseudo code; credit_delta = UF minus college credits, per course (all +1); lecture without lab = partial; COP3502C = unmapped; a C suffix matches the page code; MAC 2311 meets Warrington's MAC 2233 slot; MAC 2312 meets UF Bio BA's "or higher MAC course"; abstain reasons are reused unchanged. Out-of-scope items null out the unsupported field: origin for unsupported_college, destination+program for unsupported_destination, program for unsupported_major.
**New in this round:**
- **Failed (F), withdrawn (W) and in-progress parts** are never "met". A W or F course counts as "none". If one half of a pair is W, F or in progress, the pair is "partial" (bundle or requirement).
- **W/F courses go in `courses`**, because they appear on the student's transcript. Courses the student says were never taken are left out.
- **Grades:** the USF business page says C- is not sufficient (h691: STA 2023 C- → none). The USF CS page requires a B or higher for programming, Calc I and Physics I, so no USF CS item has a grade below B in those slots. A C in MAC 2312 is used because the page accepts "C or higher" there (h696).
- **No USF CS in_progress statuses** ("cannot be in progress").
- **Mixed supported+unsupported destination requests** are labelled unsupported_destination (h727, h728).
- **University-as-sender** questions (USF→UF, UF→USF) are labelled unsupported_college (h718, h719).
- **Same-name trap:** Santa Fe Community College (NM) appears in the API university list as id 1676, separate from Santa Fe College (38).

**Hard items** (96, 63%): h603 h605 h609 h611 h612 h614 h615 h619 h624 h625 h635 h640 h642 h643 h644 h645 h646 h647 h648 h654 h660 h666 h667 h668 h670 h672 h673 h674 h676 h677 h678 h680 h681 h682 h683 h684 h685 h686 h687 h688 h689 h690 h691 h692 h693 h694 h695 h696 h697 h698 h699 h700 h701 h702 h703 h704 h705 h706 h707 h708 h709 h710 h711 h712 h713 h714 h715 h718 h719 h721 h723 h727 h728 h729 h730 h731 h732 h733 h734 h735 h736 h737 h738 h739 h740 h741 h742 h743 h746 h747 h748 h749 h750 h751 h752 h753

**Ambiguities I avoided:**
- **FSCJ's 2026-27 catalog** has only combined-lab science (BSC 2010C, CHM 2045C, PHY 2048C/2053C) and no ACG 2001/2011, CGS 1570, CIS 1400 or COP 2250. No FSCJ item depends on these, apart from out-of-scope items that are abstained anyway.
- **Not found in the Santa Fe 2026-27 search:** CHM 1045L, MAC 1104, CGS 1570, ZOO 2303. I dropped them.
- **Valencia 2026-27** has no MAC 1147, STA 2014, CGS 1060, PSY 1012H or BSC 2010/2011. Valencia's API-only rows for these (e.g. STA2014→QMB2100) are unused, and no VC science item is used for UF.
- **BC/MDC CHM 1045/1046 and BC MAC 2311 (5 cr):** the chemistry is used only for USF ("CHM x045"), never for UF chemistry slots. BC MAC 2311 is never used as a UF direct or credit item. College MAC 2312 → UF MAC 2234 (4 vs 3 cr, a negative gap) is unused.
- **SF ACG 2001:** the API maps it alone to ACG2021, which conflicts with USF's "x001 AND x011". It is used only where the page rule decides the answer (bundle h665, h668).

**Official page vs the example file's requirement ids.** I used the example ids, and the gold follows the official pages.
- **USF CS** has 4 prerequisites, matching the 4 keys. The page's grade minimums (B / C) are not encoded in the ids.
- **USF business** "Computers in Business" lists CGS x100, x530, x570, x531, x000 and MAN x812 under key CGS2100, so CGS 1060C and CGS 2510C → none, and CGS 1000/1100/1100C → met. Introductory Statistics includes STA x122 and QMB x100. Calculus includes MAC 2230.
- **Holdout-3 discrepancy:** holdout 3 used FSCJ ACG 2001/2011 (h445 and others). Those codes did not appear in today's FSCJ 2026-27 catalog search.
