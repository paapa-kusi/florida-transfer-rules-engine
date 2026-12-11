# Holdout 2: authoring notes (blind, 2026-12-11)

**Method.** Written blind: I did not read audit/, archive/, scripts/, data/, eval/questions.json, run_eval.cjs, RESULTS.md or AUTHORING_NOTES.md. I read holdout-questions.json and HOLDOUT_NOTES.md only for the JSON shape, the requirement ids, and to avoid reusing their exact combinations. 129 questions, ids h201–h329. 56 are marked hard in the generator (≥1/3): negation, a second college named, spaced or hyphenated codes, a target named in place of the college course, mixed done/in-progress lists, and supported-sounding unsupported majors.

**Sources, all fetched 2026-12-11.** HTTP requests were paced ≥1.3 s per host, with no auth.
- **USF equivalency API**: 36 prefixes × 5 colleges, all pages. A generator assertion checks every API-based gold against the fetched rows (EQ, pseudo/elective, no-equivalent, conflict, absent). Evidence notes cite row ids and dates.
- **UF**: the Warrington matrix and admissions page, the CISE and CLAS criteria pages, the numbering-rule sentence (catalog.ufl.edu/UGRD/admission), and UF credits from catalog.ufl.edu/search.
- **USF major-requirements page.**
- **College 2026-27 catalogs**:
  - Broward and Valencia: per-prefix course pages.
  - Santa Fe: acalog course pages (catoid=28).
  - FSCJ: catalog.fscj.edu course search.
  - These four were rendered in local headless Chrome via Playwright: Broward, Valencia and Santa Fe return an empty 202 to plain curl, and FSCJ's page is JS-rendered.
- **Not used:** FSCJ's Coursedog JSON API answered "Unauthenticated", so I stopped there.

**Conventions.** Same keys and categories as holdout 1.
- `requirements` is set only for program_status.
- elective_only `targets` = the USF pseudo code.
- `credit_delta` = UF credits minus college credits, **per course**. Every multi-course credit_gap item has the same gap of 1 in each course.
- Lecture without its lab, ACG 2001 without ACG 2011 and MAC 1140 without MAC 1114 count as `partial`.
- COP3502C is always `unmapped`.
- A C suffix (Valencia ACG 2021C/2071C/CGS 2100C/COP 2360C) matches the USF page's "x021/x071/x100/COP 2360", as holdout 1 does.
- MAC 2311 meets "MAC 1147 … or higher MAC course" (UF Bio BA).

**Choices you may disagree with.**
1. **credit_gap reuse.** Only 6 unused single (college, ACG/ECO) combos had verifiable credits. MDC is blocked, and Valencia's matrix "ACG 2071" vs catalog "ACG 2071C" is ambiguous. The other 4 items are two-course questions that reuse holdout-1 singles inside a new pair.
2. **Miami Dade credits are unverified.** mdc.curricunet.com returns 403 to every request, including robots.txt. MDC items rest on USF API rows only and are flagged in their evidence. There are no MDC credit_gap items.
3. **New abstain_reason `unknown_course` (h329, BC "XYZ 9999").** The brief asks for unknown courses, and none of the existing reasons fits. Drop this item if the scorer rejects new reasons.
4. **Other choices.**
   - SF ACG 2001 alone is avoided for USF programs, because the API maps it straight to ACG2021 while the major page requires x001 AND x011.
   - Broward CHM 1045/1046 are avoided for UF Bio, because they fall outside the last-three-digits rule.
   - Combined-C science courses (FSCJ PHY 2048C, BSC 2010C; Valencia PHY 2048C) are avoided in UF programs.
   - Broward COP 2360C is avoided as not_listed, because the API has COP2360 without the suffix.

**Product-vs-official discrepancies in requirement ids.** The gold follows the official USF page.
- **USF Computer Science.** The page lists 4 prereqs (Programming Concepts, Calc I, Calc-based Physics I + lab, Calc II). The example file's `PHY2049` key is not on the page, so my USF CS gold has only COP2510, MAC2311, MAC2312 and PHY2048. The page's Programming list (COP 1220/2030/2224/2360/2510/2800) excludes COP 1334, so h280 marks it `none`.
- **USF Biology.** The page has 6 prereqs. The example's 7th key `BIO_ORG_OR_PHY_SEQ` does not exist on the page and is omitted. The 6th (orgo I, Physics I, Calc II or Statistics) keeps the example id `BIO_STAT_CALC2`.
- **Broward CGS 1060C.** It meets UF CGS 2531 (matrix) but is not in the USF "Computers in Business" list (CGS x100/x530/x570/x531/x000, MAN x812), so it is `none` for USF finance (h277).
- **Valencia CGS 2100C / ACG 2071C.** These are elective-only at the USF course level but count at program level (page wording).
**Limits.** Labels are from sources only, and nothing was tuned toward any product answer. UF lab credits were not fetched separately. Admission and scope abstentions rest on the product scope stated in the brief.
