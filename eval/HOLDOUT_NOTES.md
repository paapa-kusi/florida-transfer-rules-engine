# Holdout question set: authoring notes (blind, 2026-12-11)

**Method.** I wrote this blind. I did not read audit/, eval/questions.json, eval/run_eval.cjs, eval/AUTHORING_NOTES.md or archive/, and I did not use data/equivalency. Every gold label comes from official sources I fetched live on 2026-12-11:
- **USF equivalency API**: queried by prefix (ACG ECO MAC STA CGS COP BSC CHM PHY ENC SLS PSY AMH MUL) for all 5 colleges, every page, 1.3 s apart. The generator checks each API-based gold against the fetched rows: equivalent, pseudo/elective, no-equivalent, conflict and absent. Evidence notes cite the row ids.
- **UF sources**: the Warrington tracking matrix and admissions page; the CISE and CLAS criteria pages; the statewide-numbering rule on catalog.ufl.edu/UGRD/admission; and UF course credits from catalog.ufl.edu/search pages.
- **USF selective-major page.**
- **College catalog credits** (2026-27): Broward from course-descriptions HTML; Valencia, Santa Fe and FSCJ through Playwright with system Chrome; Miami Dade from the curricunet JSON page endpoints.

**Conventions used in `expected`.**
- `requirements` is filled only for program_status. It is null for every other category.
- Empty lists are `[]`. Scalars that don't apply are null.
- For abstain, origin, destination and program are set only when the question names a supported key.
- elective_only `targets` = the USF pseudo course code as published, e.g. `COP2800C` (flagged pseudo_course=true).
- credit_gap `targets` = the UF course. `credit_delta` = UF credits minus college catalog credits.
- in_progress is course-level: it gives the target the course would map to once completed.
- In program_status, a course whose credits fall short (e.g. 3-credit ECO 2013 against UF's 4) still counts as `met`. Lecture without its lab (PHY 2048, BSC 2011, PHY 2049), or ACG 2001 without ACG 2011, counts as `partial`.
- UF CISE COP3502C is always `unmapped`.

**Credit gaps.** All 12 are at UF Warrington: UF lists ACG 2021, ACG 2071, ECO 2013 and ECO 2023 at 4 credits, and all 5 colleges list them at 3. For USF, no tested course had college credits below the USF target credits, so there are no USF credit_gap items. Every direct_equivalent item has college credits ≥ destination credits.
**Conflicts.** 21 course keys have contradictory ACTIVE rows with no end_date. I used 5:
- MDC CGS1570 and Broward CGS1570: no-equivalent vs CGS1570
- SF SLS1601 and Valencia SLS2940: no-equivalent vs pseudo elective
- MDC CHM1045: CHM1045 (0 cr) vs CHM2045

Others: Valencia CGS1060, PHY2049C, PSY1012H, SLS1505, SLS2941; MDC CGS1060, ENC1131; Broward MAC1133, PHY1001; SF SLS1260, SLS1265.
**Ambiguities I avoided.**
- Course-suffix mismatches between the matrix and current catalogs: the matrix lists FSCJ "CGS 1100" (catalog: CGS 1100C), MDC "CGS 1060" (catalog: CGS 1060C) and Valencia "ACG 2071" (catalog: ACG 2071C).
- PHY 2048C/2049C at FSCJ and Valencia.
- USF targets with credit 0 that aren't pseudo courses (placeholders such as CGS1000(0), ACG2011(0), BSC2010C(0)).
- Broward's CHM 1045 against UF's CHM 2045 under the last-three-digits rule.
**Product vs official discrepancies.** In each case the gold follows the official page.
1. **USF Computer Science.** The product has a PHY2049 requirement, taken from the CPM. It is not on the USF admission page, which lists 4 prereqs: Programming Concepts, Calc I, Calc-based Physics I + lab, Calc II. The product's COP2510 options also add COP 2250 and COP 2220 (from FUSE), which the admission page doesn't list. The holdout never needs those options and marks PHY2049 `none` only when no Physics II was taken.
2. **USF Biology.** The product has 7 requirements (BIO_STAT_CALC2 plus BIO_ORG_OR_PHY_SEQ, from the CPM). The admission page has 6, and its sixth accepts CHM x210, PHY x053/x048, MAC x242/x312/x282 or STA x023. The gold marks BIO_ORG_OR_PHY_SEQ `none` only for students who took no orgo or physics.
3. **Warrington matrix.** It has an 8th column (UF MAC 2234; colleges MAC 2312) that is not among the 7 prereqs on the admissions page. It also omits MAC 2311, which the admissions page accepts ("MAC 2233 OR MAC 2311"). The product follows the admissions page, which is correct.
4. **USF course-level vs program-level.** The API gives elective-only credit for Valencia ACG 2021C, MDC COP 2800 and ACG 2001 (except Santa Fe's ACG 2001, which maps to ACG2021). The USF major page, however, accepts ACG x021, COP 2800 and ACG x001 + x011 for the program prereqs. Gold follows the API for "what does it transfer as" questions and the major page for program questions.
5. **UF numbering rule.** The statewide-numbering sentence on the UF admission page sits in its dual-enrollment paragraph. I applied it to CISE/CLAS prerequisites as the brief instructed.
**Unverified or limits.**
- UF lab credits (PHY 2048L etc.) were not fetched separately; I used the CISE page's "1 credit".
- The scorer's handling of `targets` for elective_only and of `[]` vs null is unknown. Check these conventions against the router's output format.
