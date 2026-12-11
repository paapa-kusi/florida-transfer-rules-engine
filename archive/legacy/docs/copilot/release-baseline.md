# Transfer Copilot release baseline

Measured on December 7, 2026 at `06f373593ad98f3e5126475e2c9f168c1e7f16d3`. The [public application](https://paapa-kusi.github.io/florida-transfer-rules-engine/showcase/copilot/) returned HTTP 200. The HTTP check establishes deployment availability.

| Area | Current evidence | Release gap |
| --- | --- | --- |
| Student flow | Static evidence browser, a fixed UF business mapping example, and a separate typed CLI prototype | No student intake that calls the live verifier and answers a scoped personal course question |
| Verified decision | The typed evaluator checks authority, effective scope, cutoff and controlling clauses. The CLI formats the decision and links. | The typed interface requires a fact document. Confirm each offered question has real evidence and separates institutional credit, degree applicability, and admission. |
| Model | The local Ollama proposer can withhold a decision the verifier already established. The public site does not use it. | Measure proposal value against verifier-only output. Remove the proposal path if it adds no benefit. |
| Real labels | The USF lookup audit contained explicit no-equivalent records and two retrospective joined examples. | Exact dated catalog joins, source reuse conditions, complete candidate pools and another receiver for the registered split. |
| Quality | Independent development QA grading and a six-question statute retry are recorded. The older held-out generation runs measure response state. | Matched held-out correctness, unsafe affirmatives, edition validity, exact citations, abstention and latency for the product and competitors. |
| Privacy | The static page filters its bundled evidence in browser memory. The prototype sends typed question scope and offered passage summaries to local Ollama. | A verified no-PII student input path and an end-to-end data-flow test. |

## Fresh clone verification

All 365 Python tests passed from a new clone of public `main`. Both export freshness checks, the legacy Node smoke, and the explorer Node smoke passed. The `florida-clas-pair` command reported Fall 2026 transition review and Spring 2027 selected check not met for its hypothetical coursework. That command exercises the legacy policy path.

```sh
python3 -B -m unittest discover -s tests
python3 -B showcase/export.py --check
python3 -B benchmarks/copilot/export_pilot.py --check
node showcase/test.mjs
node showcase/explorer/test.mjs
```

## Maintainability

| Measurement | Original scope at `fa16d88` | Current |
| --- | ---: | ---: |
| Product physical lines | 5,635 | 7,117 |
| Product source bytes | 296,080 | 348,893 |
| Product files | 23 | 32 |
| Maximum product Python CC | — | 10 |
| Maximum product JavaScript CC | — | 8 |

The product inventory is 1,482 lines over its original baseline. The budget script exits 1. It measures tracked delivery paths with Radon 6.0.1 and Lizard 1.17.31. A separate scan of tracked Python outside `archive/` found 28 functions above 10 in the tooling and tests. Its largest was `scripts/score_fresh_checklist.py:_summarize` at 71. The active product ceiling passes. The repository-wide ceiling remains open.

```sh
python3 -B scripts/check_product_budget.py --offline
git ls-files -z '*.py' ':!:archive/**' | xargs -0 uvx --offline radon==6.0.1 cc -s -n C --show-closures
```

## Release ordering

1. Start with a scoped ask-and-answer journey whose input uses only enumerated course and term fields. Make evidence dates, the result scope, and the unsupported state part of the same result. Use the existing verifier.
2. Establish a real-answer comparison before adding another student-facing dependency. Track exact agreement, coverage and failure reasons as well as safety. Keep the result separable from the admission and institutional-credit questions.
3. Extend institution coverage from dated sources after the first path is verifiable from a fresh clone. Preserve historical replay outputs when pruning superseded code. Compare the full journey with the official tool for each supported institution.

[Competition](../competitive.md) · [Equivalency sources](equivalency-data-gaps.md) · [Independent development QA](qa-7b-8b-development.md)
