# Transfer Copilot architecture decisions

| Decision | Status | Evidence |
| --- | --- | --- |
| [0001 · Catalog prerequisite source admission](0001-source-admission.md) | Reviewed development scope | 21 cited records from two archived editions. [Inventory and reuse scope](../copilot/planner-evidence.md) |
| [0002 · Prerequisite graph evaluation and trajectory protocol](0002-trajectory-evaluation.md) | Versioned development probes | Eight edge probes and one unsupported-edition probe. Agent trajectories remain unmeasured. |
| [0003 · Embedded prerequisite graph](0003-embedded-prerequisite-graph.md) | Cut | 8/8 exact edge sets, versus 0/8 direct and 6/8 after lexical prefiltering. [Ablation](../copilot/planner-evidence.md#ablation) |
| [0004 · PDF group grammar](0004-catalog-extraction.md) | Cut | Structured proposals recovered 48/49 edges versus 45/49 lexical, with 12/21 exact groups. |
| [0005 · Catalog rank filtering](0005-exact-retrieval-scope.md) | Cut | Scoped BM25 recovered 6/8 full chains versus 5/8 unscoped, with 0/1 inappropriate scope hits versus 1/1. |
| [0006 · Context headers](0006-context-headers.md) | Cut | Scoped header variants remained at 6/8 full chains. |
| [0007 · Dense and hybrid graph retrieval](0007-graph-hybrid-ranking.md) | Cut | Both improved nDCG@5 and tied scoped BM25 at 6/8 full chains. |
| [0008 · ColBERT](0008-colbert.md) | Cut | 5/8 full chains and 0.7703 nDCG@5 under the tested query limit. |
| [0009 · Cross-encoder](0009-cross-encoder.md) | Cut | 6/8 full chains and 0.8897 nDCG@5 at 447.12 ms warm median. |
| [0010 · Ablation merge gate](0010-ablation-merge-gate.md) | Enforced for this slice | [Paired ledger](../ablations.md) |
| [0011 · BM25 prefilter](0011-bm25-prefilter.md) | Cut | 6/8 complete chains with prefilter versus 8/8 without. |
| [0012 · Official course-equivalency labels](0012-official-equivalency-labels.md) | Proposed | [Public label audit](../copilot/equivalency-data-gaps.md) |
| [0013 · Naive retrieval as a QA baseline](0013-naive-qa-retrieval-baseline.md) | Cut as product component | [Independent development grading](../copilot/qa-7b-8b-development.md) |
| [0014 · UF Physics II student check](0014-uf-student-check.md) | Scoped browser release | [Finite-domain comparison](../copilot/uf-student-check.md) |
| [0015 · Retire the spent release harness](0015-retire-spent-release.md) | Retired at Git pin | [Paired regression and inventory](../copilot/retired-release.md) |
| [0016 · Measure verifier coverage explicitly](0016-headline-verifier-ablation.md) | Gate cut | [Paired QA assessment](../copilot/verifier-ablation.md) |
| [0017 · SCNS course-identity pilot](0017-scns-identity-pilot.md) | No model promoted | [GPU pilot and scope](../copilot/scns-identity-pilot.md) |

Source admission and independent reference labels are prerequisites for this measurement. Their effect on answer quality requires a separate test. Add a decision and a paired measurement before retaining a new inference component.
