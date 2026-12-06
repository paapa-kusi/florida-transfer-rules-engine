# ADR 0008 · Keep the tested ColBERT configuration out of graph retrieval

## Context

Late interaction could distinguish catalog entries using token-level matches, including overlapping course codes.

## Options considered

- Use compact BM25 course text or a dense vector per document.
- Use the public Answer.AI ColBERT Small model with masked query padding and MaxSim over the same scoped entries.

## Decision

Keep the tested configuration as an offline experiment. Continue to recover prerequisite evidence using the reviewed graph.

## Consequences

ColBERT recovered complete sets in 5/8 probes versus 6/8 for scoped BM25, and its nDCG@5 was 0.7703 versus 0.8885. The pinned query recipe truncated all eight supported queries. A longer query configuration requires a future fixed comparison with new probes. [Ablation and runtime](../copilot/retrieval-ablation.md)
