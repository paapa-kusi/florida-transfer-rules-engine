# Evaluation results (measured, deterministic router, no model call)

Scorer: `node eval/run_eval.cjs <file> [--gate]` against the shipped `audit/` bundle. "Covered" = questions whose gold is an answer; "abstention" = gold says the product must decline.

| Set | Authored by | Status | Covered exact | Correct abstention | Wrong affirmatives |
|---|---|---|---|---|---|
| `questions.json` (132 q) | blind author, frozen in df7849a | **development set** (router was tuned on it) | 101/101 | 31/31 | 0 |
| `holdout-questions.json` (134 q), **first and only untuned run** (commit ea0dd96, router at f4c8b24) | second blind author, frozen in ea0dd96 before the run | holdout | **57/95 = 60.0%** | **33/39 = 84.6%** | **4** (gate failed) |
| same file after fixes made from reading its failures | same | **now a development set** (tuned on) | 95/95 | 39/39 | 0 |

The post-fix 100% on `holdout-questions.json` is NOT a holdout number: the failures were read and fixed. The honest holdout figure for that file is the first row (60.0% / 84.6% / 4). A new, untouched holdout is required for any clean claim.

What the first holdout run exposed (all fixed generically): "SF"/"south florida"/"warrington"/"CISE" not recognised as a college/destination; "contradictory active records" only handled for one shape; credit shortfall hidden unless the student said "credit"; single-requirement questions routed to a full program checklist; USF prerequisite lists are in statewide-numbering "x" notation (ACG x001 AND ACG x011) but the data only knew the lookup's own rows; status cues ("Done:", "mid-semester", `;`); lab sections ("with lab", "2010/2010L").
