# ADR 0005 · Filter candidate evidence by exact catalog edition

## Context

The same course identifier can occur in more than one institution or edition. Text similarity has no authority to establish the applicable edition.

## Options considered

- Rank every catalog entry together and present the highest-scoring hits.
- Include scope words in the input and let the ranking model select candidates.
- Select the exact institution and edition before ranking and withhold results for an unavailable scope.

## Hypothesis

Filtering should improve unavailable-edition withholding by at least 10 percentage points while preserving same-edition edge-set recovery on a frozen held-out set. This record describes the requirement retrospectively. The completed pilot was exploratory.

## Decision

Cut the catalog rank-filter experiment with the rest of the prototype. The production verifier keeps its exact authority boundaries. [Paired result](../ablations.md)

## Consequences

On the eight supported development probes, BM25 with scoping recovered 6 complete edge sets versus 5 without it. The unscoped ranker returned hits for 1/1 unavailable editions. The scoped ranker returned none. The exact benchmark does not establish a catalog-year assignment for a specific student. [Ablation](../copilot/retrieval-ablation.md)
