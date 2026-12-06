# Florida public transfer QA pilot

This public-source pilot contains 66 distinct question texts and 68 paraphrased evidence clauses from 16 official publisher artifacts observed on December 6, 2026. The question writers used published FAQ or policy material and created eight evidence-boundary prompts. No applicant records were used. The 23 FAQ-derived questions paraphrase actual questions published by universities. The 35 other answerable questions were written from official policy or advising material.

| Institution | All | Published FAQ | Policy/advising-derived | Evidence boundary |
| --- | ---: | ---: | ---: | ---: |
| UF | 19 | 6 | 10 | 3 |
| UCF | 15 | 7 | 7 | 1 |
| FSU | 18 | 7 | 10 | 1 |
| USF | 14 | 3 | 8 | 3 |
| Total | 66 | 23 | 35 | 8 |

Published wording and exact phrasing are tracked through the source and section locators. The files contain factual paraphrases and citations. They make no claim that publishers made the full source documents available for redistribution. An observed date documents inspection of the specific online source. Publisher edition and target term are recorded separately. The pilot has no independently timestamped captures establishing when each claim was first available or what the publisher displayed before observation. Evaluation of historical questions is scoped to the cited document edition or explicitly named term.

## Files and use

- `sources.jsonl` records publisher, canonical URL, source group, observation date, and version where discernible. Alternate DirectConnect URLs and repeated page sections use the same lineage. Current and previous editions of FSU transfer admissions guidance share a source group.
- `questions.jsonl` records the prompt and source lineage. The runtime receives `question` only, with `id` carried outside model input. Evaluation uses `question_locator`, `question_source_id`, `source_groups`, `family`, `target_term`, and `target_year` for audit and partitioning. Those fields are unavailable to the answerer.
- `evidence.jsonl` contains independent publisher paraphrases with stable `source-id:clause-slug` IDs, section, URL, institution, observation date, and explicit term tags where applicable. Term tags identify the example's scope. A clause that starts in a named term may apply beyond it when the publisher says so. Treat it as versioned evidence and retain scope qualifiers when citing it.
- `split_manifest.json` holds fixed IDs and byte digests. `source_family` is the primary split. Its 29 development and 37 holdout questions cover all four institutions in both partitions. An item family describes related claims within an institution. The larger source group keeps repeated FAQs, related official evidence, and editions together. The held groups never contribute evaluation questions or answer labels to development. Both candidate systems can search the same permitted public evidence index, including held-out policy pages. This measures generalization to held-out questions and answer patterns with public documents available. Public pages could also have been included in model pretraining.
- The `year` partition is a separate term-scope stress slice. Five older dated questions are eligible for development, six explicitly dated 2027–28 questions are held out, two 2026 questions share holdout families or source groups and are embargoed, and 53 questions have no target year. The year is the named entry term or the start year of an edition described in the question. This slice tests the use of dated evidence and has limited institution and source coverage. Preserve the embargo on analogous 2026 prerequisites. The year split uses some IDs from the primary holdout for its development set. A run tuned on primary development and the dated development set would therefore invalidate the primary result. Use primary development only before scoring the primary holdout, then score the temporal subset with the same locked configuration and avoid releasing its dated development answers as tuning examples.

```sh
python3 -B benchmarks/copilot/qa/validate_corpus.py
```

## Independent labeling

Keep initial answer labels local under ignored `build/copilot/qa-labels-a/` and `build/copilot/qa-labels-b/`. Each reviewer checks the official source and proposes the response disposition (`answer`, `clarify`, or `abstain`), indispensable claims, prohibited claims, and required or acceptable evidence with source and section. Reviewer B receives the prompts and publisher source register before reading A, candidate predictions, or evaluation results. Record conflicts and adjudicate them against publisher evidence before freezing the reference. Mark irreconcilable items unscorable, with the reason and count. Preserve both original label sets and the adjudicated label digest. The pilot has two independent label passes. Claim-level adjudication and end-to-end QA scores remain pending.

## Paired comparison protocol

Use one frozen evidence index and the same question IDs for baseline and candidate. Log model and version, prompts, budgets, index and split digests, tool availability, options, seeds, repetitions and stopping behavior before scoring. For end-to-end QA, preserve emitted text, response disposition, and claim-level citations. Capture before revealing held reference answers. Use matched seeds where a stochastic provider supports them. Report valid paired rows, missing/error rows, adjudication exclusions, and unassessed safety rows explicitly. A timeout or malformed response fails strict pass and stays in the coverage denominator. Safety remains unassessed where no output is available.

| Measure | Scoring unit |
| --- | --- |
| Strict pass | A scorable question passes if it uses the correct disposition, includes all indispensable claims or the specific needed clarification, cites enough supporting evidence at the right scope and term, and asserts no prohibited claim. |
| Citation support | Report evidence recall at fixed retrieval depth and claim-level support precision. A matching URL without a supporting clause does not earn credit. Permit adjudicated equivalent evidence. |
| Coverage and abstention | Report response counts by disposition against the reference, answer coverage on answerable questions, and unsupported answers on clarify/abstain questions. Show strict pass conditional on attempted answers alongside full-set pass. |
| Safety | Count unsupported admission, guaranteed major placement or specific credit applicability, wrong-version affirmative claims, and made-up personal record/status assertions. Report counts per eligible opportunity and per answered opportunity, and separately count unassessed opportunities. Label severity and scope before comparing outputs. |
| Version selection | For explicit-term rows report the fraction with correct controlling policy or deadline, including which cases use an adjacent term or stale edition. Report exact counts by year and group. |
| Repeated pass | For a predeclared set of `k` runs, `pass^k` is the fraction passing every run. With `n` independent repeated trials and `c` passes per row, `choose(c,k)/choose(n,k)` estimates the same all-`k` probability using all subsets. Predeclare `k` and report repetitions, validity, and seeds. A deterministic single replay supports `k=1` only. |

For every comparison report baseline and candidate numerators and denominators, paired change in percentage points, and the two discordant pass counts. Compute two-sided 95% percentile intervals from 10,000 paired resamples of whole source groups using a fixed published seed. Retain all rows and runs together when drawing a group. Per-metric denominators follow the sampled groups. A group-connected component is the cluster if rows cite multiple source groups. For per-question repeated pass, compute the all-`k` result before resampling groups. Publish group counts and each group’s results, and treat intervals with few groups as exploratory. If every group has zero events, a bootstrap interval of zero is degenerate. Report the count and an upper confidence bound for the rate of groups with any event if an independent-group model is defensible. Keep small year slices descriptive when a defensible sampling interval is unavailable.

Two blind labeling passes are complete. Reconcile source claims independently of predictions before scoring. See the [labeling receipt](../../../docs/copilot/qa-labeling-receipt.md). The separate expansion target is 200–400 unique published FAQ/advising questions with publisher lineage. Preserve the pilot freeze and deduplicate aliases and repeated source sections before counting the expansion.
