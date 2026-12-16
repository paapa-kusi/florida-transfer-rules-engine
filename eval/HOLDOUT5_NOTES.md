# Holdout 5: authoring notes (blind, 2026-12-11)

**Method.** Written blind. I read only eval/holdout4-questions.json and HOLDOUT4_NOTES.md, and only for the JSON shape, labels and requirement ids. A script built all 163 items (h801–h963). It asserts every API-based gold against the fetched rows and every existence or credit claim against the fetched catalog text. It also checks that no item repeats a holdout-4 question or its (category, origin, destination, program, courses) tuple, and that every gold course code appears in the question.
**Counts:** out_of_scope 43, program_status 27, direct_equivalent 23, bundle 13, catalog_year 11, elective_only 9, no_equivalent 9, credit_gap 9, not_listed 7, in_progress 7, conflicting_records 5.

**Sources** (all fetched 2026-12-11, ≥1.3 s between requests to the same host, no auth):
- **USF equivalency API:** POST /api/proxy/course-equivalencies/search, all pages. College ids: SF 38, FSCJ 30, BC 25, VC 29, MDC 21. 43 prefixes × 5 colleges, plus 33 more prefixes for SF/FSCJ/BC/VC while looking for conflicts. Only rows that are ACTIVE, have no end_date and a start date ≤ today count.
- **UF:** the Warrington matrix and admissions page; the CISE CPS page; the CLAS prospective-students page; the numbering sentence at catalog.ufl.edu/UGRD/admission/; UF credits from catalog.ufl.edu/search and the CISE credit table.
- **USF:** the major-requirements page.
- **College 2026-27 catalogs:** Broward and Valencia per-prefix pages (curl); FSCJ's full Coursedog list (1,625 active courses, page says "2026-27 College Catalog", headless Chrome); Santa Fe acalog exact search, then the preview page (catoid 28, "2026-2027 College Catalog"), in headless Chrome.
- **Miami Dade:** mdc.curricunet.com/catalog returned **403**, so I did not try further. All MDC items are dropped except **h909** (a conflicting_records abstention resting on the API rows alone; its note says existence is unverified). Drop h909 if you want MDC excluded entirely.

**Conventions.** These follow holdout 4:
- `requirements` is set only for program_status. Elective targets = the API's pseudo code.
- credit_delta = UF credits minus college credits, per course (all +1, Warrington ACG/ECO only).
- A lecture without its lab, or a pair with one part W/F/in progress, = partial. W/F count as not completed. Courses never taken are left out of `courses`.
- COP3502C = always unmapped. A C suffix matches the page code (CGS 1100C ~ CGS 1100 / CGS x100; ACG 2071C ~ ACG 2071; COP 2800C ~ COP 2800).
- Out-of-scope items null out the unsupported field: origin for unsupported_college, destination+program for unsupported_destination, program for unsupported_major. A mixed supported+unsupported destination request is labelled unsupported_destination (h934).
- unknown_course codes are absent from that college's 2026-27 catalog **and** have no API row. Candidates I dropped because an API row exists even though the catalog lacks them: FSCJ ACG2001, FSCJ CGS2100, VC ACG2001, VC MAC1147.

**Edge cases used:**
- **Grades:** C- (h894 ACG 2011, h899 ACG 2071) and D (h897 STA 2023) fail USF business.
- **USF CS:** no item is in progress (the page says "cannot be in progress"), and every grade in a B-or-higher slot is B or better.
- **Partial bundles:** an untaken lab (h874); a failed lecture with its lab passed (h887).
- **Higher MAC:** MAC 2311 used as a "higher MAC course" for Bio BA (h892).
- **Prerequisite traps:** MAC 2233 is not in USF Bio's Calculus I list (h904). COP 2000 is not a USF CS Programming Concepts course (h901). CGS 1060C is not on USF's Computers in Business list (h898).

**Ambiguities I avoided:**
- **Combined-lab courses:** no FSCJ or Valencia combined-lab course (BSC 2010C, CHM 2045C, PHY 2048C, BSC 1010C) is used in any lab-pair requirement.
- **BC CHM 1045 for UF chemistry:** never used, although the UF numbering sentence could arguably make CHM 1045 = CHM 2045. It is used only for USF's "CHM x045".
- **Negative credit gaps:** not used (e.g. BC MAC 2311 at 5 cr, BC PHY 2048 at 4 cr).
- **Not in the SF 2026-27 search:** FIN 2100, CHM 1045, COP 2220, STA 2024, EDF 2085. EDF 2085 was a conflict candidate, so it was dropped.
- **Off-matrix CGS courses for UF:** a student's own CGS course that differs from the matrix CGS is never used for UF.

**Official page vs the example file's requirement ids.** I used the example ids.
- **USF CS:** the page's Programming Concepts list is exact codes (COP 1220/2030/2224/2360/2510/2800), not "x" patterns.
- **USF business:** "Computers in Business" includes CGS x000, so SF CGS 1000 → met (h897).
- **API vs page:** USF's API maps Valencia ACG 2021C and CGS 2100C to elective pseudo-courses (h828), but the major-requirements page's "ACG x021" and "CGS x100" accept them. The program items follow the page (h896, h878).
- **Warrington matrix vs FSCJ catalog:** the matrix lists FSCJ "CGS 1100", but the FSCJ catalog only has CGS 1100C.
