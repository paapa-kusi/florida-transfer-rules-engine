# Catalog prerequisite graph pilot

The pilot traces prerequisite course codes within a selected catalog edition. It uses 21 manually transcribed course entries from the UF 2025–2026 and FSU 2024–2025 undergraduate catalogs. Each entry points to the publisher, PDF digest and page. The records preserve alternative groups, minimum grades and qualifications outside coursework. The measured operation recovers prerequisite links across all alternatives and leaves branch selection to a later decision step. [Source admission and reuse limits](../adr/0001-source-admission.md)

A separate reader authored eight questions with expected prerequisite links and one question testing an unadmitted edition. The reader used the original PDFs without access to the input rules or evaluator. After the initial run, independent source review identified an inconsistent treatment of departmental requirements. The revised fixture scores course-entry edges and retains department rules as qualifications. The amendment changed the reference edge count from 73 to 72. All exact case counts stayed the same. These are investigator-authored questions about published course requirements. They share records across four course families, so the Wilson intervals describe the small fixed set and assume independent questions. They cannot quantify generalization to new programs or applicants. [Freeze protocol](../adr/0002-trajectory-evaluation.md) · [Fixture hashes](../../benchmarks/planner/fixture-pins.json)

## Ablation

| Method | Complete edge sets, n and descriptive 95% Wilson interval | Correct returned edges | Recovered reference edges | Unadmitted edition withheld |
| --- | --- | --- | --- | --- |
| Direct target lookup | 0/8 [0.0%, 32.4%] | 22/22 | 22/72 | 1/1 |
| Graph traversal after five BM25 hits plus the target | 6/8 [40.9%, 92.9%] | 56/56 | 56/72 | 1/1 |
| Graph traversal across the reviewed edition | 8/8 [67.6%, 100.0%] | 72/72 | 72/72 | 1/1 |

All methods use the same frozen source records and known target code. The bounded lexical comparator indexes course codes and prerequisite codes, retains the target record, and follows edges only within that subset. Unexpanded courses in the lexical arm include entries filtered out by search. In the full graph they indicate missing coverage. The 72 edges are per-question instances with overlap across questions. The wider traversal recovered 16 links omitted by the bounded comparator, on UF ACG 4341 and MAP 4341. The pilot retains in-memory traversal for scoped prerequisite evidence. It leaves vector-RAG, late interaction, reranking, and external graph storage unmeasured. [Per-question results](../../benchmarks/planner/results.json) · [Graph ADR](../adr/0003-embedded-prerequisite-graph.md)

The single missing-edition probe has a 95% Wilson interval of [20.7%, 100.0%] for each method. This demonstrates one fail-closed case. Accuracy on student transcripts, citation span exactness, transfer equivalency, admission, semester optimization, and agent trajectories remain unmeasured. Expected paths in the fixture document source ancestry. They are not reference tool-call logs.

## Reproduce

```sh
python3 -B -m benchmarks.planner.evaluate --check
```

The command verifies both fixture digests and recomputes the report using the standard library. It reads no catalog PDFs, applicant data or models. A reader can separately verify the transcription against the PDF page links in the source ADR.

The measured inventory increased from 7,117 product lines at the prior Copilot revision to 7,151 with this pilot. The 34 added lines provide the graph traversal and result type. Product maximum cyclomatic complexity stayed at 10 in Python and 8 in JavaScript. The traversal measures 5 with Radon 6.0.1. Reproduce the inventory with `python3 scripts/check_product_budget.py --offline`. That command reports a nonzero status because the current product exceeds the original 5,635-line budget.
