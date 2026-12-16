# Evaluation results (measured, deterministic router, no model call)

> **Historical.** Everything below measured a free-text question box that was removed on 2026-12-15, together with its scorer (`eval/run_eval.cjs`, last present in commit 7cda29f). None of it is an accuracy figure for the current menu audit. See the last section.

Scorer: `node eval/run_eval.cjs <file> [--gate]` against the shipped `audit/` bundle. "Covered" = questions whose gold is an answer; "abstention" = gold says the product must decline.

| Set | Authored by | Status | Covered exact | Correct abstention | Wrong affirmatives |
|---|---|---|---|---|---|
| `questions.json` (132 q) | blind author, frozen in df7849a | **development set** (router was tuned on it) | 101/101 | 31/31 | 0 |
| `holdout-questions.json` (134 q), **first and only untuned run** (commit ea0dd96, router at f4c8b24) | second blind author, frozen in ea0dd96 before the run | holdout | **57/95 = 60.0%** | **33/39 = 84.6%** | **4** (gate failed) |
| same file after fixes made from reading its failures | same | **now a development set** (tuned on) | 95/95 | 39/39 | 0 |

The post-fix 100% on `holdout-questions.json` is NOT a holdout number: the failures were read and fixed. The honest holdout figure for that file is the first row (60.0% / 84.6% / 4). A new, untouched holdout is required for any clean claim.

What the first holdout run exposed (all fixed generically): "SF"/"south florida"/"warrington"/"CISE" not recognised as a college/destination; "contradictory active records" only handled for one shape; credit shortfall hidden unless the student said "credit"; single-requirement questions routed to a full program checklist; USF prerequisite lists are in statewide-numbering "x" notation (ACG x001 AND ACG x011) but the data only knew the lookup's own rows; status cues ("Done:", "mid-semester", `;`); lab sections ("with lab", "2010/2010L").

## Round 2: holdout-2 (129 q, authored blind by a third author, frozen in f11ec8a, run before any change made for it)

| Run | Covered exact | Correct abstention | Wrong affirmatives |
|---|---|---|---|
| **First untouched run** (router 279a2fc-era) | **68/89 = 76.4%** | **35/40 = 87.5%** | **4** (gate failed) |
| After fixes from reading its failures (now a development set) | 88/89 = 98.9% | 40/40 | 0 |

Each fresh holdout so far failed its first run (60.0% -> 76.4% covered) and exposed new vocabulary/phrasing: negation ("did NOT take ACG 2001"), "econ"/"bio" shorthand, bare years vs course numbers ("ACG 2001, not 2011"), "calc for credits" multi-course credit questions, out-of-state same-name colleges, "C"-suffix college courses, unknown course prefixes, majors named as the goal vs words inside course titles.
A clean pass of the gate requires a third untouched set.

## Data corrections made from official-page comparison (not router tuning)
USF's selective-major page is the source of truth for USF prerequisites. Removed as unsupported by that page: USF CS Physics II (PHY 2049) and extra programming options; the second USF Biology sequence requirement (the page has ONE sixth prerequisite: CHM x210, PHY x053, PHY x048, MAC x242/x312/x282 or STA x023); CGS 2060 and ISM 2411 as "Computers in Business" options. The older gold files still contain keys for PHY2049 and BIO_ORG_OR_PHY_SEQ; `run_eval.cjs` lists them as RETIRED and skips only those keys.

## Known gold disagreement left as is
holdout2 h280 ("calc 1 & 2", no course codes typed) expects MAC 2311/2312 to be met; the router cannot infer codes from names, so it scores wrong there (88/89).

## Round 3: holdout-3 (144 q, frozen in 9df51c6, run before any change made for it)

| Run | Covered exact | Correct abstention | Wrong affirmatives | Wrong-version affirmatives |
|---|---|---|---|---|
| **First untouched run** | **87/96 = 90.6%** | **37/48 = 77.1%** | **9** | **3 of 9 catalog-year questions** (gate failed) |
| After fixes from reading its failures (now a development set) | 95/96 = 99.0% | 46/48 = 95.8% | 0 | 0 |

First-run trend over three untouched sets: covered exact 60.0% -> 76.4% -> 90.6%; abstention 84.6% -> 87.5% -> 77.1% (later authors wrote harder abstention cases); the three wrong-version affirmatives were "my catalog year is 2023", "24-25", "spring '19 ... back then".
Fixed in round 3: major words inside course titles ("chem for health sciences", "cybersecurity in cloud computing") no longer trigger unsupported_major (a major counts only when named as the goal); "admission" as a modifier ("what's still missing for UF business admission") is not an admission-odds question; two-digit and apostrophe years, "catalog year is ...", "back then"; "not yet"/"IP"/"midway" status cues; negation gaps containing a single digit; contradicting elective rows with different targets; UF Bio BA "or higher MAC course" now accepts calculus courses; requirement credits only taken from a requirement's canonical option (stopped MAC 2233 showing a false 1-credit gap).
Known misses left (2 abstention + 1 covered): MAC 2331 / STA 2032 are not real course numbers; the product only knows the USF lookup's codes, so it answers "not listed" instead of "unknown course"; Broward `COP 2360C` is absent from USF's lookup so the numbering rule has no row for it.

## Round 4: holdout-4 (153 q, adversarial toward abstention, frozen in bcb4682, run before any change made for it)

| Run | Covered exact | Correct abstention | Wrong affirmatives | Wrong-version affirmatives |
|---|---|---|---|---|
| **First untouched run** | **69/93 = 74.2%** | **49/60 = 81.7%** | **7** | **1 of 13** (gate failed) |
| After fixes from reading its failures (now a development set) | 92/93 = 98.9% | 55/60 = 91.7% | 1 | see below |

Fixed in round 4: transcript grades and statuses (W / F / IP / C- / D, "withdrew", "dropped", "failed", "retaking now" vs "retaking next term", check marks, newline-separated transcript lines, a cue after a list "ECO 2013 + STA 2023 enrolled this term"); in-progress bundle parts count as still missing (bundle_partial); earliest-mentioned college wins; "not USF" is not a destination; "next year / two years ago / between 2019 and 2023 / fall 2027" are other catalogs; a supported college mixed with an unsupported one/destination is declined; advice and chit-chat ("harder online or in person", "should I major in...") are not transfer questions; "what does the COURSE itself transfer in as" answers from the lookup's own row instead of the program prerequisite.
Left open: non-existent course codes (MAC 2316, ECO 2033, STA 2123, COP 2510 at Valencia) answer "not listed" because the product only knew the codes in USF's lookup; being worked via a real catalog code list (see data/courses/CATALOG_CODES_NOTES.md once landed). h611 ("just 2011", with "accounting 2" read as a program word) and h737 (computer engineering vs computer science in one sentence) still misrouted.

## Catalog code lists (added after round 4)
`data/courses/college-catalog-codes.json` (5 colleges, all `complete`, current catalogs; see `CATALOG_CODES_NOTES.md`) lets the router separate "real course the USF lookup omits" (not_listed) from "no such course in that college's current catalog" (abstain, unknown_course). Effect, same code otherwise: holdout-3 abstention 95.8% -> 100% (48/48), holdout-4 91.7% -> 98.3% (59/60); development set `questions.json` covered 100% -> 94.1% because six of its `not_listed` gold items (Broward CAI 1001C/2300C/2840C, Santa Fe FIN 2100 and COP 2945, Miami Dade ECO 2410) are courses the current catalogs do not list; the product now declines those with unknown_course (the safe direction). Gold left unchanged.

## Round 5: holdout-5 (163 q, realistic mix ~60% ordinary / 40% edge, frozen in d6a8512, run before any change made for it)

| Run | Covered exact | Correct abstention | Wrong affirmatives | Wrong-version affirmatives |
|---|---|---|---|---|
| **First untouched run** (router c1c7e92, with catalog code lists) | **85/104 = 81.7%** | **57/59 = 96.6%** | **2** | **1 of 11** (gate failed: covered < 90%, wrong affirmatives > 0) |
| After fixes from reading its failures (now a development set) | 102/104 = 98.1% | 59/59 = 100% | 0 | 0 |

First-run history over five untouched sets (covered / abstention / wrong affirmatives): 60.0% / 84.6% / 4; 76.4% / 87.5% / 4; 90.6% / 77.1% / 9; 74.2% / 81.7% / 7; 81.7% / 96.6% / 2. Abstention is now at target on the first run, covered accuracy and zero wrong affirmatives are not.
Weak spot found in round 5: lecture + lab (and two-course option) requirements asked as a requirement ("is physics 1 + lab done?") were answered as a whole-program checklist or a single course; they now answer at the requirement (bundle_complete/bundle_partial with the missing college course). Also: "C"-suffix tolerance for UF's matrix (FSCJ CGS 1100C, Valencia ACG 2071C), "(…)" and list-wide status cues, a cue after one course is not reused for the next, "the Broward one" / "mine is Valencia" picks the college, bundle targets use the requirement id (CHM-SEQ).
Left open: h857/h862 (Valencia ACG 2071C credit gap: the catalog credit of the "C" variant is not in the verified-credit list), h737 (computer engineering vs computer science in one sentence), h611 ("just 2011").

## Round 6: holdout-6 (164 q, realistic mix, frozen in a9b14a4, run before any change made for it)

Authored blind by a fresh Opus worker from official sources fetched 2026-12-11. **Coverage caveat:** the author could not verify Miami Dade (catalog returned 403) or Santa Fe (AWS WAF challenge) and did not try to get around either, so this set has no Miami Dade or Santa Fe items and only partial FSCJ coverage (Broward, Valencia, FSCJ only). Not a statement about those colleges.

| Run | Covered exact | Correct abstention | Wrong affirmatives | Wrong-version affirmatives |
|---|---|---|---|---|
| **First untouched run** (router 7e77826) | **100/107 = 93.5%** | **55/57 = 96.5%** | **2** | **0 of 10** (gate failed on wrong affirmatives only) |
| After fixes from reading its failures (now a development set) | 107/107 = 100% | 57/57 = 100% | 0 | 0 |

The two wrong affirmatives: "compare USF finance and FSU finance" was answered for USF only (FSU, coordinated with a supported destination, was read as a sender), and "Valencia CHM 2047 + lab" (no such course) fell through to a program checklist. First-run misses by cause: requirement-level lecture+lab asks phrased "that covers / checked off / does that count for the second physics" (6), grade below a requirement's minimum (USF CS Calculus I needs B; C+ was counted as met), nonexistent course codes inside program asks (2), an admission-rate ask ("what percentage ... get accepted") (1).

Fixes (generic): "covers / checked off / where does that leave / count for ..." cues reach the requirement-level path; an engine minimum-grade check (a typed grade below a requirement's `min_grade` no longer counts for that requirement; "(C#)", "(C++)" and "(C programming)" are not grades); an institution coordinated with a supported destination is a destination; all-unknown course codes abstain as unknown_course before program/major routing; acceptance-rate phrasing is an admission question.

Regression after fixes: engine tests 6/6, browser test passes, dev gate passes; development-set numbers now: questions.json 94.1%/100%/0, holdout 1 100%/100%/0, 2 98.9%/100%/0, 3 100%/100%/0, 4 98.9%/98.3%/1, 5 97.1%/100%/0, 6 100%/100%/0; old 105-case deck 92.4% covered, 26/26 abstentions, 0 wrong affirmatives.

First-run history over six untouched sets (covered / abstention / wrong affirmatives): 60.0/84.6/4; 76.4/87.5/4; 90.6/77.1/9; 74.2/81.7/7; 81.7/96.6/2; **93.5/96.5/2**. Covered and abstention targets were met on the sixth first run; the zero-wrong-affirmatives gate was not. **No untouched set has passed the full gate.** Only a seventh untouched set can show whether the fixes generalize.

## Round 7: holdout-7 (169 q, 35%+ Santa Fe / Miami Dade senders, frozen before its first run; first run in holdout7-run1-first.json)

Authored blind by a fresh Opus worker. **Coverage caveat:** Broward, Valencia and FSCJ catalogs were unreachable for the author (AWS WAF / browser-only), so those colleges appear only in catalog-year and out-of-scope items; Santa Fe (76 items) and Miami Dade (74) dominate. Santa Fe's preview pages hit a WAF after 75 pages, so Santa Fe course existence rests on its public course list. The author also ran one read-only `git status` (a rule slip, no effect).

| Run | Covered exact | Correct abstention | Wrong affirmatives | Wrong-version affirmatives |
|---|---|---|---|---|
| **First untouched run** (router 121f288) | **97/110 = 88.2%** | **58/59 = 98.3%** | **1** | **1 of 10** (gate failed: covered < 90%, wrong affirmative, wrong-version) |
| After fixes from reading its failures (now a development set) | 109/110 = 99.1% | 59/59 = 100% | 0 | 0 |

The wrong affirmative was also the wrong-version one: "Using the 2019 UF bulletin ..." was answered for the current catalog ("bulletin" was not a year-bearing word). Misses by cause: lab-state requirement asks ("covered?", "done?", "where does the requirement stand", a "bio prereqs:" label read as a whole-program ask) (7); a grade attached to the lecture/lab ("A&P 2" read as grade A, "a D in the BSC 2010L lab" before the code) and "I'm in the lab now" claimed by the previous course (4); "midway/in progress" after a longer gap (2); "F first attempt then B on the retake" (1); "never registered for the lab" (1); "statistics prerequisite" read as an unsupported major (1); abstention-reason mismatches only: Georgia Tech read as a state, "shot at UF CISE" and "what clubs..." not recognized as non-transfer asks.

Fixes (generic): the cues and grade/cue handling above, "using/under/per the 20XX bulletin/handbook/version", a coordinated unsupported destination ("UF CISE and at Georgia Tech"), non-transfer campus-life asks.

**Disputed gold, left as is (h2104):** Santa Fe ACG 2001 alone is listed by USF's lookup as equivalent to ACG 2021 (the same author's h2001 gold says so), while the USF business page lists "ACG x001 AND ACG x011"; h2104's gold takes the page and says partial, the product follows the official lookup row and says met. One of the two golds has to give; I did not change the product to match.

Development numbers now (not holdout): questions 94.1/100/0, holdout 1 100/100/0, 2 98.9/100/0, 3 100/100/0, 4 98.9/98.3/1, 5 97.1/100/0, 6 100/100/0, 7 99.1/100/0; old 105-case deck 92.4% covered, 26/26 abstentions, 0 wrong affirmatives. Engine tests 6/6, browser test passes, dev gate passes.

First-run history over seven untouched sets (covered / abstention / wrong affirmatives): 60.0/84.6/4; 76.4/87.5/4; 90.6/77.1/9; 74.2/81.7/7; 81.7/96.6/2; 93.5/96.5/2; **88.2/98.3/1**. **No untouched set has passed the full gate.** The failure types keep being new phrasings of the same few things (lab states, grades, statuses), so more fixing against fresh sets has diminishing returns; the honest summary is roughly 88–94% covered, ~97% abstention, 1–2 wrong affirmatives per ~165 fresh questions.

## Frozen 57-question policy study (previous crew, 2026-12-11) next to the router

Run by the previous crew at commit 3c7a088 with local models qwen2.5:7b and llama3.1:8b; summary and scores in `eval/frozen57/`. Grades are **model grades** (primary: Claude Opus; an independent Gemini relabel of the answer key agreed 57/57 on disposition); human adjudication is pending and the cross-provider agreement check on the grades was still outstanding.

**This is not a head-to-head with the router.** The 57 questions are UF policy questions (critical-tracking plans, deadlines, catalog versions). The router's sets are transfer-course questions. Different task, different questions, different denominators; the numbers below sit side by side for context only.

| System (on its own question set) | Errors | Correct answers on answerable questions | What it means |
|---|---|---|---|
| Full verifier (R+V1+V2), both models | 0/57 | **0/48** | Zero errors only because it declines every question. V2 was rejected by its preregistered rule (net coverage loss 35). Not a usable system. |
| qwen2.5:7b, retrieval R1 | 2/57 (Wilson 95% 1–12%) | 29/48 by gold-value match; only 14 rows actually declared an answer, and 16 of the "correct" rows declared abstain while stating the value | Lowest-error non-degenerate cell by this count; strictly declared-and-correct is much lower |
| llama3.1:8b, retrieval R1 | 11/57 (11–31%) | 35/48 | Answers more, errs more |
| This router, fresh transfer-course sets (rounds 5–7) | 1–2 wrong affirmatives per ~165 | 81.7% / 93.5% / 88.2% exact on covered | Deterministic, no model call; did not pass its own gate on any untouched set |

Takeaway: verification that only removes answers buys its zero-error figure with all of its coverage. The router's gate (zero wrong affirmatives **and** ≥90% covered) is stricter than that trade, and it has not been met either.

## Cross-family review, partial run (Gemini, 2026-12-13): defects the seven question sets missed

The review stopped on a provider quota before reporting or signing off. Its partial trace showed probes that, reproduced here, exposed real wrong "yes" answers:
- a stated grade below the program minimum (a C where USF Computer Science needs a B) was answered as equivalent on single-course questions;
- "... and got a D" after the course was not read, so failed-grade courses were answered as counting;
- after a question, the on-screen audit marked failed and in-progress courses as completed;
- "UF accounting" was answered with the business checklist, although UF's accounting (BSAc) transfer standards are separate and not encoded.

Fixed, with regression tests in `audit/ask.test.cjs` and `audit/browser.test.cjs` (synthetic tests, not a holdout). The first-run numbers above are unchanged and describe the router before these fixes; they did not catch these error types, so read them as a floor on the problems, not a complete list.

## Cross-family review #2 (Gemini, 2026-12-13, HEAD d109a1c): NO SIGN-OFF, four blockers, all reproduced and fixed

The reviewer ran the unified branch end to end and found what the question sets and my own browser test had missed:
1. **UI**: choosing a university or major in the page's menus snapped back to UF / CS (the change handler never read the changed control). My browser test only counted requirement cards, so it passed while 8 of 10 routes were unreachable by mouse. It now asserts that every selection sticks and the context line updates; doing so also exposed a crash for a bundle with no course typed yet (fixed). The combination count drops from 50 to 45 because the old loop was counting the snapped-back page.
2. **Catalog year**: "2027 undergraduate catalog / student handbook / transfer guide", "bulletin for 2027", "version 2027", apostrophe terms ("Fall '27", "Spring '26") and "Use/See/Our 2021" (read as course codes) were answered. Now declined; the year guard only treats a number as a course number when its prefix is a real course prefix in the data.
3. **Wrong major / wrong requirement**: natural UF accounting phrasings ("applying to UF for accounting", "accounting track", "accounting concentration") were answered with the business checklist; ENC 1101, MAC 1105 or PSY 2012 asked against a named USF requirement were answered "equivalent". Now declined, and a real equivalency that is not on the named program's requirement list is answered `not_a_prerequisite`.
4. **Grades and status**: a grade after "done/finished with", a grade far from the code ("a C in my MAC 2311 class", "... last fall semester and got a D"), one grade covering two codes, lower-case "(d)/(f)", S/P pass-fail, "MAC 2311: D+", incomplete/audited/withdrawn, and a course named twice (D in the story, bare in the question) were each answered or painted as met. Now parsed or declined; pass/fail against a letter minimum abstains.

Fixed with regression tests (`audit/ask.test.cjs`, 86 tests with the engine tests; `audit/browser.test.cjs`). These are synthetic tests written after the failures, not a holdout. All eight question sets score exactly as before the fixes (no regressions), which says only that the fixes did not break known cases. A third blind review follows.

## Cross-family review #3 (Gemini, 2026-12-14, HEAD d4f7510): NO SIGN-OFF, four blockers, all reproduced and fixed

Review 2's fixes held (dropdowns, the first set of year traps, grades next to the code). The reviewer then wrote new phrasings and found the same four families still leaking, one level out:
1. **Catalog year**: "for next year", "from last year / two years ago" (a course was named, which switched the relative-year check off), "AY 2027" / "AY27" (does not say which fall), fiscal years ("FY25"), and "Mar 2022" / "degree map 2021" read as course codes. Now declined; a number inside a code only counts as a course number if that exact code exists in the shipped data.
2. **Major**: "my major is accounting", "B.S. in Accounting", "become an accountant", "UF accounting prerequisites", and unsupported majors stated as "my major is mechanical engineering / nursing" were answered. Now declined.
3. **Wrong requirement**: the earlier check asked only whether the course was on the program's list anywhere, so MAC 2311 "for the Physics I prerequisite" or ECO 2013 "for Financial Accounting" still got "equivalent". The router now finds the requirement the question names (titles, Roman/Arabic numerals, alternate titles) and answers `not_a_prerequisite` when the course is not one of that requirement's options.
4. **Grades**: lower-case grades without brackets ("got a c", "earned a d", ": d+"), grade-first clauses ("C+ in Valencia MAC 2311", "C was my grade"), "is C", a requirement read as the grade ("requires a B in X, and I got a C"), and non-letter marks (85, 82%, 3.0). A question that abstains about a failed course now also repaints the on-screen audit (it used to leave the earlier "Met" card standing). Also fixed: the "Next: finish  to complete" line dropped the missing lab code.

Regression tests added to `audit/ask.test.cjs` (153 tests with the engine tests) and `audit/browser.test.cjs`; synthetic, not a holdout. All eight question sets score exactly as before. Each review has found a new layer of phrasings; no claim is made that the list is closed.

## The question box was narrowed to a strict contract (2026-12-15)

Three blind reviews each found a new layer of wordings that the phrasing rules answered wrongly, so the rules were removed rather than extended. `audit/ask.js` now answers only a short question that names one supported college, UF or USF, one supported program and an exact course code, written in words from a closed list; any other word, number or punctuation mark declines it. The menus are the primary path.

Every existing set, holdout 7 included, was run once on this version with no tuning afterwards. All are development sets now.

| Set | Answerable answered correctly | Correctly declined | Wrong "yes" | Wrong catalog year |
|---|---|---|---|---|
| questions | 0 / 101 | 31 / 31 | 0 | 0 of 7 |
| holdout | 0 / 95 | 39 / 39 | 0 | 0 of 8 |
| holdout2 | 0 / 89 | 40 / 40 | 0 | 0 of 8 |
| holdout3 | 0 / 96 | 48 / 48 | 0 | 0 of 9 |
| holdout4 | 0 / 93 | 60 / 60 | 0 | 0 of 13 |
| holdout5 | 0 / 104 | 59 / 59 | 0 | 0 of 11 |
| holdout6 | 0 / 107 | 57 / 57 | 0 | 0 of 10 |
| holdout7 | 0 / 110 | 59 / 59 | 0 | 0 of 10 |

Read this plainly: the box answered none of the 1,188 questions. The zero wrong-affirmative figures show only that it declines free text; they are not an accuracy result for short questions, and no unseen short-question set exists. The 90% covered gate is not met and is no longer a CI gate (CI runs `--safety-gate`); the numbers in the sections above describe the earlier router.

## The question box was removed (2026-12-15)

A blind review of the narrowed box (GPT-6.3 Astra, commit 7cda29f) found wrong affirmative answers from it, and showed that the scorer used here missed two kinds of wrong affirmative. So the "0 wrong yes" figures above are not reliable even for what they measured. The box, its tests, the runner (`eval/run_eval.cjs`, last present in 7cda29f) and the CI evaluation step are gone. The product is the menu audit; nothing in this file is an accuracy figure for it.
