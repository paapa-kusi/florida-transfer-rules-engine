# ADR 0006 · Leave catalog context headers out of graph candidate ranking

## Context

Placing catalog metadata beside the course text may give a ranker clues about context. Those clues compete with the course codes after tokenization.

## Options considered

- Include institution and edition labels in each indexed document.
- Retain institution and edition as exact metadata and index course facts alone.

## Hypothesis

Headers should improve complete edge-set recovery by at least 5 percentage points at the same input token budget. This record describes the requirement retrospectively. The completed pilot was exploratory.

## Decision

Use metadata for scope and omit repeated headers from the graph candidate text.

## Consequences

Adding a factual institution and edition header left all three scoped rankers at 6/8 complete edge sets. Scoped BM25 nDCG@5 moved from 0.8885 to 0.8713. The header improved dense nDCG@5 and reduced hybrid nDCG@5 on the same probes. No unscoped header variant withheld the unavailable edition. [Ablation](../copilot/retrieval-ablation.md)
