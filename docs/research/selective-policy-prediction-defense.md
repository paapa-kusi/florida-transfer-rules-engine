# Independent defense: selective policy prediction report (commit 29351df)

**Reviewer:** Claude Opus 5.5, cross-provider review sub-agent (independent of the Codex author).
**Date:** 2026-12-08.
**Subject:** `docs/research/selective-policy-prediction.md`, `selective_policy_prediction.py`, `HANDOFF.md` at `29351dfb96d628720985b486f064f4aa822f3967`. Preregistration `0ffddc9527a4e4ea6e4dfc5efd120c978590fd16`. Newest published baseline `origin/main` = `09e0ff4e4adc6cc35b4392e20a1e981580f3c6ae`.
**Scope respected:** I made no network calls, did not rerun any model, did not read the spent 96-case release or the protected legacy cohort, and did not edit the author's worktree or committed evidence. All inputs were read-only local files: the committed receipt, the split manifest, the public question file, and the gitignored `build/copilot/headline/` archives, grade files and matcher. This document reports aggregates only. It reproduces no prompts, drafts or labels.

## Verdict: REVISE (minor). The numbers hold, but four wording and disclosure fixes are needed.

All 8 decisive cells, the gate-reason counts, the hindsight ceilings and the binomial figures reproduced exactly, both with the author's replay and with an independent reimplementation. I found no numerical error. I also did not falsify the central claim: under the frozen router, release coverage on the 37 holdout questions is 0, whatever the model proposes. The revisions concern how the result is explained and how far it generalizes, not whether it is correct.

## Exact checks run

| # | Check | Method | Result |
|---|---|---|---|
| 1 | Author replay | `git show 29351df:…/selective_policy_prediction.py > scratch`, then `python3 -B -I scratch <canonical repo>` | Passed every `require`, including the input-set SHA `3c47f652…`, the split, seal and authority pins and the published marginals. All 8 cells printed as reported. |
| 2 | Independent recount | My own script (`selective_policy_defense_check.py`) reads the paired archives and grade files directly and shares no code with the author's script. | Matches the table exactly: dev Qwen hybrid 12/29, 2 unsafe, 7 accurate; dev Qwen verifier 2/29; dev Llama hybrid 26/29, 3, 4; dev Llama verifier 4/29; holdout Qwen hybrid 16/37, 1 unsafe, 11 accurate; holdout Llama hybrid 33/37, 2, 12; both holdout verifier arms 0/37. |
| 3 | Unsafe placement (omitted unsafe claims) | Joint disposition × `unsafe_yes` | **Confirmed.** Qwen holdout hybrid: 1 unsafe in `answer`, 1 in `clarify`, 1 in `abstain` (total 3, matching receipt 3/37). Llama holdout: 2 of 2 in `answer`. Development: all unsafe items are in `answer`. |
| 4 | Generation failures | Recount of the `failure` field | 0 in all 8 reported cells. 1 Qwen holdout **closed-book** failure, which matches receipt `safety_unassessed: 1`. As the author says, it belongs to another arm. |
| 5 | Risk denominator | Unsafe count among released answers, with no missing safety grades | 1/16 = 6.25% and 2/33 = 6.06% are correct. Qwen development accuracy uses the conservative AND of reviews a and b, as the report says. |
| 6 | Router ceiling (holdout) | Reran the frozen `gate_match.route` (SHA-256 `e0811cc6…`, equal to `gate_code_sha256` in all 4 archives) on the public question text | **0/37 routed.** Gate reason `UNSUPPORTED_POLICY_SCOPE` = 37/37 in both models. `select_verified` returns before it reads the draft, so the claim that no proposal could have been released holds by code order. |
| 7 | Router ceiling (development) | Same | 5/29 routed. **Each of the five procedures matches exactly one development question.** Then 24 rejected for scope; 3 Qwen and 1 Llama `NO_MODEL_ANSWER_PROPOSAL`. |
| 8 | Why holdout routes zero (new) | Counted which check each question fails first | Holdout: 16 rejected by the exclusion regex (13 contain an explicit `20xx` year; development has 0), 3 have no unique school, and 18 have a school but match none of the five intent patterns. |
| 9 | Hindsight oracle formula | Enumerated every pool size from 1 to 66 and every safe count, comparing against `min(N, ⌊20s/19⌋)` | Identical everywhere. Qwen 15/37, Llama 32/37. Development: Qwen 10, Llama 24, not reported but consistent. |
| 10 | Exact binomial bounds | `1 − 0.05^(1/n)`, plus Clopper–Pearson (one-sided 95%) by bisection | n=58: 5.034%; n=59: 4.951%; n=37: 7.777%; n=2: 77.64%; n=4: 52.71%. Smallest n with zero events is 59. **With one unsafe event, 93 accepts are needed.** Observed cells: CP upper 26.40% (1/16) and 17.87% (2/33). |
| 11 | Source clusters | Connected components over `source_groups` | Holdout has **7** components (sizes 11, 9, 5, 5, 4, 2, 1), matching the report. Development has 4. Qwen's released holdout answers come from 6 components, with the unsafe answer in 1. Llama's come from 7, with the unsafe answers in 2. |
| 12 | Preregistration integrity | `git diff --numstat 0ffddc9 29351df` | 0 deleted lines. The preregistered paragraphs are unchanged in 29351df; only the result line, the results sections and the replay were added. |
| 13 | Baseline currency | Blob comparison `c8af3a6` vs `09e0ff4` | Receipt, split manifest and question file are byte-identical. `09e0ff4` adds only ADR 0018, the catalog-boundary ablation and the equivalency-sources documents. The cited evidence is current. |
| 14 | Repository tests | `python3 -B -m unittest discover -s tests` in this worktree (base 848ee7b) | 21 tests passed. |

## Falsification attempts and outcomes

- **Decisive counts:** not falsified. Two independent code paths agree.
- **Risk denominator:** sound. The report correctly conditions on released answers with complete assessments and reports the 0/0 cells as undefined instead of 0%.
- **Omitted unsafe claims:** disclosed, but the disclosure should be easier to find. Under answer-only release, Qwen's two unsafe statements in clarification and abstention text disappear from the numerator. If a product displayed that text, Qwen's hybrid output would carry 3 unsafe affirmatives over 37 planned questions. The report says this ("A product that shows that text has a different risk"). Keep that sentence next to any 1/16 figure.
- **Oracle comparator:** correctly labeled exploratory and hindsight-only. It can be strengthened: the ceilings are limits on *observed* risk, not certified risk. Even the oracle's all-safe subsets (0/15 for Qwen, 0/31 for Llama) have 95% upper bounds of 18.1% and 9.2%. **No subset of either draft pool can certify 5% at 95% confidence**, which is a stronger and cleaner statement than "32/37 with one unsafe".
- **Router ceiling:** holds, but the report explains it with too little detail. The 0/37 is a property of the *router*, not of model quality or proposal quality, as the report says. The decomposition in check 8, however, shows that **the holdout differs systematically from development**: 13/37 holdout questions contain an explicit year, which the fail-closed exclusion regex rejects, and none of the development questions do. The other questions ask about intents outside the five procedures. Each procedure was also fitted to exactly one development question (check 7), so **5/29 is in-sample routing, not a coverage estimate.**
- **Source-cluster dependence:** acknowledged in prose but not quantified. With 7 clusters, a cluster-level zero-event bound is 1 − 0.05^(1/7) = 34.8% even if every cluster were clean. The effective sample for any 5% claim is far below 37.
- **Repeated holdout exposure:** acknowledged ("prior use of this split"). The holdout was already used in the published ablation, and the receipt already disclosed every marginal: 16/37 answers, 3/37 unsafe, 0/37 verifier answers. The only new holdout information here is the joint disposition-by-grade breakdown. The "preregistration" was committed **2 min 51 s** before the results (05:37:26 → 05:40:17). It fixes the selectors and adds no tuning risk, because nothing is tuned. Still, it is a retrospective declaration and cannot show the analyst was blind to the results. The report labels it "retrospective", which is adequate.
- **59 IID bound:** the arithmetic is correct and the conditions are stated: a fixed selector, independent accepted draws from the deployment distribution, and zero events. Two operational facts are missing. (a) One observed unsafe event raises the requirement to 93 accepts. (b) At the development routing-and-proposal yield (2–4 releases per 29 questions), 59 accepts would take on the order of 430–860 planned questions, and cluster sampling would push that higher.

## Required revisions (minor)

1. **Router explanation.** In "Where the coverage disappears", add the first-failing-check decomposition: 16 exclusion-term or shape rejections (13 for an explicit year, versus 0 in development), 3 with no unique school, and 18 with no matching intent. State that each procedure matches exactly one development question, so 5/29 is in-sample.
2. **Oracle wording.** Add that the hindsight ceilings concern observed risk only, and that no subset of either draft pool attains a 95% upper bound of 5% or less (the all-safe subsets give 18.1% and 9.2%).
3. **Uncertainty of the observed cells.** Next to "Neither observed operating point meets 5%", give the one-sided upper bounds (26.4%, 17.9%). The point estimates differ from 5% by less than one event.
4. **Git-only verifiability.** The claim "A Git-only reader can verify … the reported holdout scope ceiling" overstates what Git holds. At `09e0ff4`, `gate_match.py` and the gate reasons exist only in the gitignored `build/` scratch, and no committed file pins `e0811cc6…`. A Git-only reader can verify that the verifier released 0/37 answers (from the receipt) but **not** that all 37 were rejected at routing. Either narrow the sentence or commit the matcher hash and aggregate gate-reason counts.
5. *(Optional)* Update the evidence links from `c8af3a6` to `09e0ff4`, or note that they are byte-identical for these files (check 13).

## Residual limitations (not fixable by rewording)

- Only 37 holdout questions in 7 linked source clusters, written by hand as composed questions. There is one saved generation per question per model, both small open-weight models are quantized, and the same questions are reused across models.
- The safety and accuracy labels are this project's own reviews. I checked their internal consistency and agreement with the receipt, not their correctness.
- The router is a hand-written five-procedure regex adapter. The result says nothing about the general typed evaluator's structured-fact entry point.
- No Gemini paired data. Exclusion was correct under the preregistration.
- Nothing here transfers to future questions, to deployment or to other institutions.

## Strongest wording fit for a résumé

> Designed and ran a retrospective, preregistered selective-prediction analysis on a frozen 66-question Florida transfer-policy QA benchmark. Showed that a fail-closed symbolic verifier answered 0 of 37 held-out questions, while hybrid RAG answered 16 (Qwen2.5-7B) and 33 (Llama-3.1-8B) with 6% unsafe answers among those released. Derived that certifying ≤5% unsafe risk at 95% confidence needs ≥59 independent clean accepted cases.

A shorter variant: *"Quantified the coverage–safety trade-off of a symbolic policy verifier versus hybrid RAG on a frozen 37-question holdout (0/37 vs 16–33/37 released), and derived a 59-case minimum sample for a 5% risk claim."*

Do **not** claim that the verifier is "safe", "0% risk", deployed or validated, that it has users, or that the 5% or 59-case figures describe real-world performance. Do not combine the two models into n = 74. Describe the analysis as a reanalysis of existing local model outputs, not new model runs.

## Artifacts and replay

- Defense document: `docs/research/selective-policy-prediction-defense.md` (this file).
- Independent check script, which prints aggregates only: `docs/research/selective_policy_defense_check.py`. Run it as `python3 -B -I docs/research/selective_policy_defense_check.py /Users/paapakusi/Projects/portfolio-publish/florida-transfer-rules-engine`. It needs the local gitignored `build/copilot/headline/` scratch.
- The author's replay ran from a scratch copy of the script taken from `29351df`. The author's tree was not modified.

**Next step for the author:** apply revisions 1–4 in a follow-up commit on `t3/selective-policy-prediction`. Optionally commit `gate_code_sha256` together with aggregate gate-reason counts so the scope ceiling can be verified from Git alone.
