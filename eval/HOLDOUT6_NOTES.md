# Holdout 6: authoring notes (blind, 2026-12-11)

**Method.** Written blind. I read only eval/holdout5-questions.json and HOLDOUT5_NOTES.md, and only for the JSON shape, labels and requirement ids. A script built all 164 items (h1001–h1164). It asserts every API gold against the fetched rows and every existence or credit claim against the fetched catalog text. A rule evaluator computes every program_status gold from the official page rules, and the script fails on ambiguous lecture+lab states. It also checks that every gold course code appears in the question and that no item repeats a holdout-5 question or its (category, origin, destination, program, courses) tuple.
**Counts:** out_of_scope 42, program_status 28, direct_equivalent 23, bundle 15, catalog_year 10, elective_only 9, no_equivalent 9, credit_gap 8, in_progress 8, not_listed 7, conflicting_records 5.
**Sources** (all fetched 2026-12-11, ≥1.3 s between requests to the same host, no auth):
- **USF equivalency API:** POST /api/proxy/course-equivalencies/search, all pages. Ids BC 25, VC 29, FSCJ 30, SF 38. 99 prefixes for BC/VC/FSCJ. Only rows that are ACTIVE, have no end_date and a start date ≤ today count.
- **UF:** Warrington matrix and admissions page; CISE CPS transfer page (cise.ufl.edu/admissions/transfer/cps-transfer-requirements/); CLAS prospective-students page; the numbering sentence at catalog.ufl.edu/UGRD/admission/; UF credits from catalog.ufl.edu/search (ACG 2021/2071 and ECO 2013/2023 are 4 cr).
- **USF:** the major-requirements page (Accounting, Finance, Computer Science, Biology).
- **Broward:** per-prefix course pages (sidebar "2026-2027 Edition"; the PDF link on the page still says 2025-2026, so I ignored it).
- **Valencia:** per-prefix pages ("2026-27 Catalog").
- **FSCJ:** Coursedog list at catalog.fscj.edu/courses, in headless Chrome.
**Colleges dropped (no bypass attempted):**
- **Miami Dade:** mdc.curricunet.com/catalog returned **403** in headless Chrome. No MDC items.
- **Santa Fe:** content pages at catalog.sfcollege.edu return HTTP 202 with `x-amzn-waf-action: challenge` (AWS WAF), so course existence can't be verified. No Santa Fe items.
- **FSCJ (partial):**
  - Coursedog's JSON API answered 401, so I didn't use it.
  - At list pages 51–65 (courses IND… to MVW…) the site showed a "confirm you are human" check. I didn't solve it, and my script's last request was page 82. Pages 66–82 happened to load normally.
  - FSCJ items use only courses on captured pages, so there are no MAC/MAN/MAR items for FSCJ. Unknown-code checks use fully captured prefixes only (ACG, PHY).
  - The rendered page text doesn't print a catalog year, so FSCJ evidence says "current catalog".
**Conventions** (same as holdout 5):
- `requirements` is set only for program_status. Elective targets = the API pseudo code. credit_delta = UF credits minus college credits, per course (+1 everywhere; Warrington ACG/ECO only).
- W/F count as not completed. A lecture without its lab, or with its lab failed or withdrawn, = partial. A two-part requirement with both parts in progress = in_progress.
- Out-of-scope items null out the unsupported field. Mixed supported+unsupported destination requests (h1137, h1138) = unsupported_destination.
- unknown_course codes are absent from the college's catalog prefix list **and** from the API.
- C suffixes match page codes (ACG 2021C ~ ACG x021, COP 2360C ~ COP 2360, CGS 1100C ~ CGS x100).
**Ambiguities avoided:**
- **Combined-lab courses** (VC BSC1010C/CHM1045C/PHY2048C, FSCJ BSC2010C/PHY2048C) are never used for a lecture+lab requirement. That's why the UF/USF lab items are mostly Broward, the only college with separate labs I could verify.
- **Broward CHM 1045/1046** are never used for UF CHM 2045/2046 (the numbering sentence would make them equivalent, but that's arguable). They're used only for USF "CHM x045/x046".
- **No mixed lecture-done + lab-in-progress states in program_status.** I did use one in a bundle (h1050 = partial, following holdout-5 h866).
- **No negative credit gaps:** BC MAC is 5 cr and PHY2048/2049 are 4 cr, so no credit question uses them. No D grades for UF programs (UF pages give no per-course minimum). USF CS items have no in-progress courses ("cannot be in progress").
- **MAC 2233 is never used for UF Biology BS** (the page has a Fall 2026 transition note) or as a "higher MAC course" for Bio BA. MAC 2311 is used as higher MAC for Bio BA (h1087).
**Reuse I couldn't avoid:** credit_gap can only use 4 Warrington codes per college, and the only verified separate-lab college is Broward. So some single courses reappear from holdout 5, but always in a new tuple (another program, another pairing, or another disposition): Broward ACG2001/2011, BSC2010/L, PHY2048/L; VC ACG2021C.
**Official pages vs the example file's requirement ids.** No requirement in the example ids is missing from the pages, and none is extra. Notes:
- **USF Biology `BIO_STAT_CALC2`:** the name sounds like stats/Calc II only, but the page's sixth item also accepts CHM x210, PHY x053 and PHY x048. I followed the page.
- **USF CS:** Physics I also accepts PHY x045/x045L. Programming Concepts is an exact list (COP 1220/2030/2224/2360/2510/2800), so BC COP 1334C → none (h1096).
- **USF business:** "MAC 2230" is an exact code. CGS 1060C isn't on the Computers in Business list (h1089, h1091).
- **UF CLAS Biology BS / CLAS CS:** both pages add Fall 2026 transition notes (MAC 2311 for BS, PHY 2054/2049 w/ lab for CS). Gold follows the listed requirements.
