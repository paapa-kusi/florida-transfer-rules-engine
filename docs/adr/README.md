# Transfer Copilot architecture decisions

| Decision | Status | Evidence |
| --- | --- | --- |
| [0001 · Catalog prerequisite source admission](0001-source-admission.md) | Reviewed development scope | 21 cited records from two archived editions. [Inventory and reuse scope](../copilot/planner-evidence.md) |
| [0002 · Prerequisite graph evaluation and trajectory protocol](0002-trajectory-evaluation.md) | Versioned development probes | Eight edge probes and one unsupported-edition probe. Agent trajectories remain unmeasured. |
| [0003 · Embedded prerequisite graph](0003-embedded-prerequisite-graph.md) | Retained for scoped evidence traversal | 8/8 exact edge sets, versus 0/8 direct and 6/8 after lexical prefiltering. [Ablation](../copilot/planner-evidence.md#ablation) |
| [0004 · PDF extraction review gate](0004-catalog-extraction.md) | Diagnostic only | Structured proposals recovered 48/49 edges versus 45/49 lexical, with 12/21 exact groups. |
| [0005 · Exact retrieval scope](0005-exact-retrieval-scope.md) | Retained | Scoped BM25 recovered 6/8 full chains versus 5/8 unscoped, with 0/1 inappropriate scope hits versus 1/1. |
| [0006 · Context headers](0006-context-headers.md) | Omitted | Scoped header variants remained at 6/8 full chains. |
| [0007 · Dense and hybrid graph retrieval](0007-graph-hybrid-ranking.md) | Benchmark only | Both improved nDCG@5 and tied scoped BM25 at 6/8 full chains. |
| [0008 · ColBERT](0008-colbert.md) | Benchmark only | 5/8 full chains and 0.7703 nDCG@5 under the tested query limit. |
| [0009 · Cross-encoder](0009-cross-encoder.md) | Benchmark only | 6/8 full chains and 0.8897 nDCG@5 at 447.12 ms warm median. |

Source admission and independent reference labels are prerequisites for this measurement. Their effect on answer quality requires a separate test. Add a decision and a paired measurement before retaining a new inference component.
