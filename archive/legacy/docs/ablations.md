# Paired component ablations

The catalog pilot uses identical frozen source requirements and investigator-authored queries in each paired arm. The extracted prerequisites come from eight archived PDF pages and 21 reviewed entries. The ranking trials used a shared top-five output budget. The embedded-graph trial read the full reviewed scoped catalog. The original trials did not match model token budgets, run paired latency measurements, or preregister these thresholds. The ranking and extraction settings were fixed during each run and ranked outputs were recorded. These are development and diagnostic results. The product promotion set and full-system leave-one-out study remain outstanding.

<!-- catalog-ablations:start -->

| Component | Metric(s) | Without | With | Δ with 95% CI | n | Eval set | Cost/latency impact | Verdict (keep / cut) |
| --- | --- | ---: | ---: | --- | ---: | --- | --- | --- |
| Embedded graph | Complete edge sets | 0/8 | 8/8 | +100.0 pp [-100.0, +100.0] | 8 | Catalog pilot | Paired time unmeasured | Cut |
| BM25 prefilter | Complete edge sets | 8/8 | 6/8 | -25.0 pp [-100.0, +100.0] | 8 | Catalog pilot | Paired time unmeasured | Cut |
| Exact-edition rank filtering | Complete edge sets | 5/8 | 6/8 | +12.5 pp [-100.0, +100.0] | 8 | Catalog pilot | Paired time unmeasured | Cut |
| Exact-edition rank filtering | Unavailable edition withheld | 0/1 | 1/1 | +100.0 pp [-100.0, +100.0] | 1 | Unavailable edition | Paired time unmeasured | Cut |
| PDF group grammar | Reviewed links recovered | 45/49 | 48/49 | +6.1 pp [-100.0, +100.0] | 49 | Catalog PDF pages | 2.68 s full extraction, paired time unmeasured | Cut |
| Context headers | Complete edge sets | 6/8 | 6/8 | +0.0 pp [-100.0, +100.0] | 8 | Catalog pilot | Paired time unmeasured | Cut |
| Nomic dense ranking | Complete edge sets | 6/8 | 6/8 | +0.0 pp [-100.0, +100.0] | 8 | Catalog pilot | Paired time unmeasured | Cut |
| Reciprocal-rank fusion | Complete edge sets | 6/8 | 6/8 | +0.0 pp [-100.0, +100.0] | 8 | Catalog pilot | Paired time unmeasured | Cut |
| ColBERT Small | Complete edge sets | 6/8 | 5/8 | -12.5 pp [-100.0, +100.0] | 8 | Catalog pilot | 44.73 ms p95 with, paired time unmeasured | Cut |
| MiniLM cross-encoder | Complete edge sets | 6/8 | 6/8 | +0.0 pp [-100.0, +100.0] | 8 | Catalog pilot | 567.45 ms p95 with, paired time unmeasured | Cut |

<!-- catalog-ablations:end -->

## Naive RAG development comparison

| Component | Metric(s) | Without | With | Δ with 95% CI | n | Eval set | Cost/latency impact | Verdict (keep / cut) |
| --- | --- | ---: | ---: | --- | --- | --- | --- | --- |
| Naive RAG, Qwen2.5 7B | Full accuracy / unsafe affirmative | 2/29 / 2/29 | 14/29 / 1/29 | +41.4 / −3.4 pp, both [−100, +100] pp | 29 | Public-source QA development | p95 4.264 → 4.347 s | Cut as product component |
| Naive RAG, Llama 3.1 8B | Full accuracy / unsafe affirmative | 0/29 / 4/29 | 2/29 / 2/29 | +6.9 / −6.9 pp, both [−100, +100] pp | 29 | Public-source QA development | p95 3.040 → 2.713 s | Cut as product component |

The fixed 29-question cohort spans four source groups. This retrospective baseline test has no product promotion claim. [Grading and uncertainty](copilot/qa-7b-8b-development.md)

## UF prerequisite workflow comparison

| Component | Metric | Without | With | Δ with 95% CI | n | Eval set | Cost/latency impact | Verdict |
| --- | --- | ---: | ---: | --- | ---: | --- | --- | --- |
| UF Physics II browser check | Correct scoped result delivered | 0/9 | 9/9 | +100 pp, exhaustive domain | 9 | Official UF Spring 2027 rule, all input pairs | 2,265 fewer asset bytes, no interaction requests | Keep |

This is a finite-domain release check. It has no sampling interval or generalization claim. [Evidence and reproduction](copilot/uf-student-check.md)

## Closed release retirement

| Component | Metric | Without | With | Δ with 95% CI | n | Eval set | Cost/latency impact | Verdict |
| --- | --- | ---: | ---: | --- | ---: | --- | --- | --- |
| One-shot release harness in the live tree | Pinned historical outputs reproduced | 9/9 | 9/9 | 0 pp, exhaustive replay | 9 | Public archived outputs | 1,398 runtime lines removed, latency unmeasured | Cut |

The without arm executes the retained pin. The replay covers every archived output and has no sampling interval. [Retirement verification](copilot/retired-release.md)

## Held-out QA and SCNS identity experiments

| Component | Metric | Without | With | Δ with 95% CI | n | Eval set | Cost/latency impact | Verdict |
| --- | --- | ---: | ---: | --- | ---: | --- | --- | --- |
| Qwen hybrid verifier | Unsafe affirmatives / full accuracy | 3/37 / 18/37 | 0/37 / 0/37 | −8.1 pp [−100, +100] unsafe | 37 | Public-source QA holdout | No second model call, all answers withheld | Cut |
| Llama hybrid verifier | Unsafe affirmatives / full accuracy | 2/37 / 12/37 | 0/37 / 0/37 | −5.4 pp [−100, +100] unsafe | 37 | Public-source QA holdout | No second model call, all answers withheld | Cut |
| MiniLM embeddings versus BM25 | Correct top choices | 8/9 | 9/9 | +11.1 pp [−100, +100] | 9 | SCNS identity pilot | GPU batch and CPU query timings measured separately | Cut for promotion |
| LoRA adapter | Correct top choices | 9/9 | 9/9 | 0 pp [−100, +100] | 9 | SCNS identity pilot | 0.560 s fit section | Cut |
| Cross-encoder reranking | Correct top choices | 9/9 | 9/9 | 0 pp [−100, +100] | 9 | SCNS identity pilot | 0.042 s added 20-pair batch | Cut |

Source-group or prefix-group bounds apply to the paired changes. The 37-question holdout gate verified no question. The SCNS experiment ranks two known candidates and does not decide institutional credit. [QA report](copilot/verifier-ablation.md) · [SCNS report](copilot/scns-identity-pilot.md)

## How to read the interval

Delta is the mean paired difference in percentage points over the same case or edge instances. Cases and edges can be dependent within a catalog edition. The two-sided 95% intervals use Hoeffding's bound for weighted, bounded edition-level means, with weights equal to each edition's share of the fixed denominator. The calculation assumes independent editions and allows arbitrary dependence inside each edition. It clips to the feasible range of minus 100 to plus 100 percentage points. Two editions, or one for the unavailable-edition probe, yield the full range in these comparisons. Neither the intervals nor the source coverage support population-level claims. Descriptive per-arm Wilson intervals in the historical report are not paired intervals.

The without arm for the graph uses direct lookup, and the without arm for the prefilter uses the full graph. The graph also recovered 8/8 versus 6/8 for the bounded lexical arm. Exact-edition filtering refers to the retired ranking experiment. The production verifier still requires explicit evidence scope. Source admission and independent reference labels define this evaluation; they are evaluation prerequisites.

The merge rule requires a committed ADR before implementation, a prespecified minimum meaningful improvement and resource budget, a paired interval excluding zero in the favorable direction, and evidence that the budget is met. The independent reviewer checks the row first. A cut removes the implementation from the active checkout. The cut findings retain receipts and historical revisions. Review the registered cohort and use this same procedure for the final leave-one-out study after the full system is assembled. [Decision](adr/0010-ablation-merge-gate.md)

## Recheck the evidence

```sh
python3 -B -m benchmarks.planner.ablations --check
```

The check verifies the receipt digests and the two published tables, with the standard library and no model inference. Model and graph implementations remain in the [historical experiment revision](https://github.com/paapa-kusi/florida-transfer-rules-engine/tree/eb97b697798379bb0b5698de8216dffeee066530/benchmarks/planner). The graph scores and model ranking receipts can be inspected there and in the current fixture directory. Existing FAQ retrieval results are reported separately and cannot be substituted for the catalog pilot's evaluation.
