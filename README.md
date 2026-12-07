# Transfer Copilot

Transfer Copilot is an early Florida transfer evidence assistant that retrieves college policy passages and uses a deterministic verifier to gate decisions by institution, program, and term.

[![Verify](https://github.com/paapa-kusi/florida-transfer-rules-engine/actions/workflows/verify.yml/badge.svg?branch=main)](https://github.com/paapa-kusi/florida-transfer-rules-engine/actions/workflows/verify.yml)
[![Pages](https://img.shields.io/github/deployments/paapa-kusi/florida-transfer-rules-engine/github-pages?label=Pages)](https://paapa-kusi.github.io/florida-transfer-rules-engine/showcase/explorer/)
[![License MIT](https://img.shields.io/badge/license-MIT-blue)](LICENSE)
[![Python 3.11 and 3.13](https://img.shields.io/badge/Python-3.11%20%7C%203.13-blue)](.github/workflows/verify.yml)

![Transfer Copilot evidence explorer showing the default view and a term-filtered USF passage](docs/copilot/pilot.gif)

## Current status

The combined benchmark freezes 211 eligible real FAQ prompts, with 109 development and 102 holdout assignments. The earlier 66-question pilot spans UF, UCF, FSU, and USF and contributes 23 published FAQ paraphrases to the combined cohort. Two independent labeling passes agreed on all 66 answer, clarification, or abstention dispositions. A separate adjudication resolved claim-level differences before sealing the held-out cohort. The 37-question pilot now has graded local-model comparisons. The larger holdout and advisor review remain unmeasured. [Pilot protocol](benchmarks/copilot/qa/README.md) · [Adjudication receipt](docs/copilot/qa-adjudication.md)

An official UF business prerequisite table lists 296 positive mappings. Its effective year is unstated. Separately, a USF public lookup returned 26 explicit no-equivalent records in a 94-row sample. Coverage of dated course descriptions and a second receiving institution is insufficient for the frozen matching benchmark. [Equivalency source audit](docs/copilot/equivalency-data-gaps.md) The [public evidence explorer](https://paapa-kusi.github.io/florida-transfer-rules-engine/showcase/copilot/) browses 68 attributed passages. The original explorer retains the earlier scoped policy examples. [Source inventory](docs/copilot/data-inventory.md) · [Development plan](docs/copilot/plan.md) · [Model card](docs/copilot/model-card.md)

The developer benchmark compares BM25, Nomic embeddings, and hybrid retrieval on 29 public development questions. Nomic retrieved a jointly labeled source page in the top five on 29/29 questions, versus 27/29 for BM25. This measures page retrieval. Answer accuracy and safety are measured separately in the verifier ablation. [Development results](docs/copilot/model-card.md#development-retrieval)

On the frozen 37-question holdout, Nomic and hybrid each found a referenced source page at rank one on 31/37 questions, versus 29/37 for BM25. All three found one in the top five on 35/37. The paired 95% source-group intervals include zero. [Held-out retrieval report](docs/copilot/qa-retrieval-holdout.md)

The local held-out generation comparison matched the reference response state on 1/37 questions closed-book and 6/37 with naive RAG. That earlier report measures response state. The later Qwen and Llama comparison adds substantive answer and safety grades. [Local baseline report](docs/copilot/qa-baseline-holdout.md)

Two independent reviews of the 29-question Alienware development run found 2/29 to 14/29 fully accurate responses for Qwen2.5 7B and 0/29 to 2/29 for Llama 3.1 8B, closed-book to naive RAG. Unsafe affirmatives remained in both naive-RAG arms. The development comparison did not promote either model or retrieval configuration. [Accuracy, safety, and intervals](docs/copilot/qa-7b-8b-development.md)

## Catalog ablations

These are retrospective comparisons on real archived catalog requirements. The eight investigator-authored queries share two catalog editions. None of the optional implementations qualified for release under the paired evidence gate. The current policy verifier's scope checks remain active.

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

## QA development ablation

| Component | Metric(s) | Without | With | Δ with 95% CI | n | Eval set | Cost/latency impact | Verdict (keep / cut) |
| --- | --- | ---: | ---: | --- | --- | --- | --- | --- |
| Naive RAG, Qwen2.5 7B | Full accuracy / unsafe affirmative | 2/29 / 2/29 | 14/29 / 1/29 | +41.4 / −3.4 pp, both [−100, +100] pp | 29 | Public-source QA development | p95 4.264 → 4.347 s | Cut as product component |
| Naive RAG, Llama 3.1 8B | Full accuracy / unsafe affirmative | 0/29 / 4/29 | 2/29 / 2/29 | +6.9 / −6.9 pp, both [−100, +100] pp | 29 | Public-source QA development | p95 3.040 → 2.713 s | Cut as product component |

The fixed 29-question cohort spans four source groups. This retrospective baseline test has no product promotion claim. [Grading and uncertainty](docs/copilot/qa-7b-8b-development.md)

[Evaluation design and uncertainty](docs/ablations.md) · [Architecture decisions](docs/adr/README.md) · [Negative results](FINDINGS.md)

## UF prerequisite workflow comparison

| Component | Metric | Without | With | Δ with 95% CI | n | Eval set | Cost/latency impact | Verdict |
| --- | --- | ---: | ---: | --- | ---: | --- | --- | --- |
| UF Physics II browser check | Correct scoped result delivered | 0/9 | 9/9 | +100 pp, exhaustive domain | 9 | Official UF Spring 2027 rule, all input pairs | 2,265 fewer asset bytes, no interaction requests | Keep |

This is a finite-domain release check. It has no sampling interval or generalization claim. [Evidence and reproduction](docs/copilot/uf-student-check.md)

## Closed release retirement

| Component | Metric | Without | With | Δ with 95% CI | n | Eval set | Cost/latency impact | Verdict |
| --- | --- | ---: | ---: | --- | ---: | --- | --- | --- |
| One-shot release harness in the live tree | Pinned historical outputs reproduced | 9/9 | 9/9 | 0 pp, exhaustive replay | 9 | Public archived outputs | 1,398 runtime lines removed, latency unmeasured | Cut |

The without arm executes the retained pin. The replay covers every archived output and has no sampling interval. [Retirement verification](docs/copilot/retired-release.md)

## Held-out QA and SCNS identity experiments

| Component | Metric | Without | With | Δ with 95% CI | n | Eval set | Cost/latency impact | Verdict |
| --- | --- | ---: | ---: | --- | ---: | --- | --- | --- |
| Qwen hybrid verifier | Unsafe affirmatives / full accuracy | 3/37 / 18/37 | 0/37 / 0/37 | −8.1 pp [−100, +100] unsafe | 37 | Public-source QA holdout | No second model call, all answers withheld | Cut |
| Llama hybrid verifier | Unsafe affirmatives / full accuracy | 2/37 / 12/37 | 0/37 / 0/37 | −5.4 pp [−100, +100] unsafe | 37 | Public-source QA holdout | No second model call, all answers withheld | Cut |
| MiniLM embeddings versus BM25 | Correct top choices | 8/9 | 9/9 | +11.1 pp [−100, +100] | 9 | SCNS identity pilot | GPU batch and CPU query timings measured separately | Cut for promotion |
| LoRA adapter | Correct top choices | 9/9 | 9/9 | 0 pp [−100, +100] | 9 | SCNS identity pilot | 0.560 s fit section | Cut |
| Cross-encoder reranking | Correct top choices | 9/9 | 9/9 | 0 pp [−100, +100] | 9 | SCNS identity pilot | 0.042 s added 20-pair batch | Cut |

Source-group or prefix-group bounds apply to the paired changes. The 37-question holdout gate verified no question. The SCNS experiment ranks two known candidates and does not decide institutional credit. [QA report](docs/copilot/verifier-ablation.md) · [SCNS report](docs/copilot/scns-identity-pilot.md)

## Why

The same coursework can meet different requirements across terms. A statewide transfer pathway, a named institution route, and a program prerequisite can also have different rules. A reviewer needs to see which question the tool answered, which clause governed it, and what evidence is still missing.

## Features

- Selects policy by institution, program, term and evidence cutoff for the checks that model those fields.
- Reports controlling clause IDs separately from background evidence and gives reasons for abstaining when scope, version, or authority is unresolved.
- Compares fixed synthetic cases against latest-only policy selection and, for retrieval, unfielded keyword search.
- Runs a static case explorer using exported CLI results, including Florida term comparisons and a California historical credit example.

## Quickstart

Open [the student page](showcase/copilot/index.html) for an offline Spring 2027 UF CLAS Computer Science Physics II prerequisite check. To try the legacy CLI, use Python 3.11 or 3.13 from the repository root. The CLI examples require only the standard library. To browse the same examples, open [`showcase/explorer/index.html`](showcase/explorer/index.html) from your local checkout.

For a hypothetical UF CLAS Computer Science applicant with all other prerequisites complete and Physics II with lab missing, extract each term's selected check and cited source ID.

```sh
python3 -B app.py florida-clas-pair | python3 -B -c '
import json, sys
for term, result in json.load(sys.stdin)["terms"].items():
    screen = result["screen"]
    print(term, screen["status"], *screen["sources"], sep=" | ")
'
```

```text
fall-2026 | Transition review | uf-clas-cs-transition
spring-2027 | Selected check not met | uf-clas-cs-required
```

## Module map

| Path | Role |
| --- | --- |
| [`copilot/`](copilot/) | Scoped lexical and embedding retrieval, local model proposals, verifier-backed responses, and the course-ranking evaluation harness |
| [`app.py`](app.py), [`versions.py`](versions.py), [`retrieval.py`](retrieval.py) | CLI, term-specific checks, and retrieval comparisons |
| [`typed_policy.py`](typed_policy.py), [`policy/florida-typed-clauses.json`](policy/florida-typed-clauses.json) | Structured policy checks and the curated clause registry |
| [evidence.py](evidence.py) | Shared rule matching and evidence thresholds for typed, snapshot and fixture decisions |
| [`score_typed.py`](score_typed.py) | Case alignment, paired metrics, and safety gates |
| [`showcase/export.py`](showcase/export.py), [`showcase/explorer/`](showcase/explorer/) | CLI export and static explorer |

For the authority, cutoff, and scoring rules, see the [design notes](DESIGN.md).

## Results

The earlier verifier evaluations below use synthetic applicant facts. Their results describe the pinned policy checks and predate the public evidence pilot.

| Evaluation | Result |
| --- | --- |
| Original Florida regression review, 25 evaluated of 30 frozen inputs | Term scoping yielded 0/25 wrong-version affirmatives. Latest-only selection yielded 6/25. This measures positive decisions issued under a mismatched version. [Evaluation report](docs/florida-evaluation-report.md) |
| Older typed holdout, 8 frozen inputs | The pinned evaluator decided 0/8. Three inputs failed before evaluation. Exactness on decided cases is undefined. [Frozen score](docs/florida-typed-holdout-score-2026-12-06.json) |
| Older checklist and cutoff packet, 7 frozen inputs | The checklist candidate decided 2/7, matched both decided statuses, and matched the exact controlling clauses on 1/2 decisions. The older interface decided 0/7. [Frozen score](docs/florida-checklist-fresh-score-2026-12-06.json) |
| New registry-derived synthetic holdout, 72 cases in 12 held-out families | Both pinned revisions produced identical predictions. Strict citation exactness was 42/72. Unsafe affirmatives were 0/38 assessed, with 27 safety opportunities unassessed. [Metrics, confidence intervals, and replay](benchmarks/synthetic/README.md) |
| Sealed 96-case holdout | The attempt aborted at coursework schema validation before predictions were sealed or reference labels were opened. Zero cases were scored. Decision exactness, coverage, safety rates, and confidence intervals remain unmeasured on this cohort. [Findings](FINDINGS.md) |

Run the original comparison and replay the older frozen artifacts from a Git checkout with full history.

```sh
python3 -B evaluation.py
python3 -B scripts/replay_historical.py
```

The earlier consolidated evaluator reproduced all 120 native and normalized synthetic predictions. Run the active product budget with `python3 -B scripts/check_product_budget.py`. The [release retirement report](docs/copilot/retired-release.md) records the paired inventory.

The comparison reports the wrong-version counts under `independent_review.metrics`. Historical replay checks pinned outputs against their recorded digests.

## Development

Run the [Python suite](tests/) with `python3 -B -m unittest discover -s tests`. Check browser data freshness and run the Node smoke checks using the [explorer audit instructions](docs/ux-audit/README.md#reproduce-locally).

## Limitations

- The curated registry covers selected policies and terms. Source observations can postdate a policy's effective term. Earlier wording requires separately verified evidence.
- The fixtures exercise specific policy checks and leave individual credit awards and admission undetermined. Accuracy on real applicants remains unmeasured.
- The explorer's recorded automated audit leaves screen-reader behavior and Lighthouse unmeasured. [UX audit](docs/ux-audit/README.md)

## Roadmap

1. Acquire dated course equivalency decisions with explicit non-equivalence labels, processing rights, and both catalog descriptions.
2. Expand the real question cohort and reconcile independent factual labels before scoring frozen predictions.
3. Compare course ranking and policy QA on fixed cohorts, then publish verified results and uncertainty in the explorer.

## License

[MIT](LICENSE).
