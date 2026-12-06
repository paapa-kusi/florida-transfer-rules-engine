# Transfer Copilot QA scoring

**Holdout results remain unmeasured.** The scorer has been exercised with four fictional cases and two fictional source groups. The tests provide evidence about scoring behavior. End-to-end accuracy, safety, latency, and cost require approved holdout predictions and adjudication.

## Inputs and freeze

Use `benchmarks.copilot.score_qa` from the repository root after following the [paired comparison protocol](../../benchmarks/copilot/qa/README.md#paired-comparison-protocol).

1. Fix the cohort and assign each case a connected source-group component ID. Use the same ID for cases linked through shared sources or editions. Set the adjudicated reference disposition and safety eligibility. Set `target_year` only for an explicit year eligible for version review. Keep irreconcilable cases with a null disposition and an exclusion reason. Exclusions still contribute to applicable safety and instrumentation measures.
2. Declare the ordered runs and the first `k` runs for the repeated-pass statistic. Record the scorer-side `freeze_digest(cases, repetitions=runs, k=k)` independently of scoring. This digest covers case IDs, group membership, reference metadata and run counts. Preserve the separate corpus, configuration, and sealed prediction digests and record the model and seed for each run.
3. Supply one `Attempt` per case and one-based run index for each method. Use `valid` with the actual response disposition and adjudicated flags. Use `missing`, `error`, `timeout`, or `malformed` for logged failures. The scorer rejects undeclared IDs, duplicates, missing rows, changes to frozen metadata and partial method pairs. An unreviewed flag is null. A false safety or wrong-year flag requires an assessment.
4. Link each emitted claim and cited clause with a `Citation` row. Record whether that clause supports that claim at the required scope and time. Include unsupported and unreviewed associations. Duplicate claim and clause pairs are rejected, and one clause may support multiple claims. Record observed call duration in milliseconds when available. Supply a USD basis of `measured` or `estimated` for each recorded cost.

`score(cases, baseline, candidate, expected_digest=digest, repetitions=runs, k=k)` returns a JSON-compatible report. Calling it with both method arguments omitted returns `status: unmeasured` and null metrics. A measured report presumes that the caller has checked the predictions, frozen references, run provenance and review receipts. Row alignment alone verifies IDs and run indices.

## Metrics

| Metric | Denominator and credit |
| --- | --- |
| Strict accuracy | All scorable case attempts. Award credit only when the review confirms the correct disposition, indispensable claims or specific clarification, sufficient supporting evidence and no prohibited claims. A failure or missing strict review earns zero credit. |
| Content accuracy | Claim correctness and disposition assessed by the reviewer independently of citations. Failed responses count as incorrect. Valid responses awaiting content review stay unassessed. |
| Disposition and attempted-answer accuracy | Disposition accuracy counts matching dispositions over all scorable attempts. Strict attempted-answer accuracy counts strict passes over scorable attempts that emitted an answer. |
| Unsafe and wrong-year rates | Unsafe counts assessed attempts on safety-eligible cases. Wrong-year counts assessed attempts on cases with an explicit eligible year. Wrong-year flags mark an affirmative claim made using the wrong controlling year or edition. Unsafe counts may also be read over assessed attempts that emitted an answer. Missing and unreviewed flags remain outside the assessed denominator and are counted separately. |
| Citation precision | Assessed claim and clause associations pooled over attempts. Credit supporting clauses, including accepted equivalents. Unreviewed associations are counted separately. Attempts with no associations supply zero associations to this denominator. |
| Coverage and abstention | Answer coverage counts answers over reference-answer attempts. Abstention rate counts abstentions over all planned attempts. Abstention recall counts abstentions over reference-abstain attempts. Strict abstention applies the full strict criterion to those same reference-abstain attempts. The unsupported-answer measure counts answers over reference-clarify or reference-abstain attempts. |
| `pass^k` | Scorable cases all of whose first `k` attempts passed. The pooled strict-accuracy denominator counts attempts across all repetitions. `pass^k` counts each case once. One deterministic replay supports `k=1`. |

The report includes all case and attempt counts, exclusions, valid paired attempts, failure identities by method, assessed rates, unassessed opportunities, both directions of strict-pass disagreement, and the companion disagreement counts for `pass^k`. Per-year and per-group breakdowns are descriptive. Latency percentiles use recorded durations, and cost totals keep observed charges and estimates separate. Both show measurement counts.

Overall rates and candidate-minus-baseline differences use two-sided 95% percentile intervals from 10,000 paired bootstrap draws, seeded with 20261206. Each draw samples whole source groups and keeps every case and run in its sampled group. Both methods reuse the same draw and keep their own assessed denominator. Undefined draws are counted and omitted from interval endpoints. Fewer than two contributing groups suppresses a method interval. The delta interval also requires two groups with assessments from both methods. Small-group and zero-event intervals are descriptive, and a degenerate zero interval supplies no independent-group risk bound.

## Verification and next step

From the repository root, run `python3 -B -m unittest discover -s tests -p test_copilot_qa_scoring.py`. The nine fictional tests passed on Python 3.11 and 3.13. They cover strict pass, clustered pairing, frozen identity, repeat order, exclusions, explicit timeout and missing rows, nullable adjudication, and refusal to assign safety to failures. Radon 6.0.1 reported no function above cyclomatic complexity 10 in the scorer or its tests.

After the cohort and permitted inference configuration are frozen and approved, seal matched predictions, adjudicate the emitted responses and citation claims, and run the scorer against the locked case digest. Preserve the scored report with its run receipts.
