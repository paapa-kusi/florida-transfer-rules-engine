# ADR 0005 · Filter candidate evidence by exact catalog edition

## Context

The same course identifier can occur in more than one institution or edition. Text similarity has no authority to establish the applicable edition.

## Options considered

- Rank every catalog entry together and present the highest-scoring hits.
- Include scope words in the input and let the ranking model select candidates.
- Select the exact institution and edition before ranking and withhold results for an unavailable scope.

## Decision

Retain exact scope matching upstream of catalog ranking. Missing editions produce no hits. Keep program-specific qualifications outside the course-entry graph until reviewed program records support them.

## Consequences

On the eight supported development probes, BM25 with scoping recovered 6 complete edge sets versus 5 without it. The unscoped ranker returned hits for 1/1 unavailable editions. The scoped ranker returned none. The exact benchmark does not establish a catalog-year assignment for a specific student. [Ablation](../copilot/retrieval-ablation.md)
