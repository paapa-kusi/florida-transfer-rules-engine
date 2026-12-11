# Evaluation results (measured, deterministic router, no model call)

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
