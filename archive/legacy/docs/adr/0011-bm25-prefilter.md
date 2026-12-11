# ADR 0011 · Cut the BM25 prefilter from the catalog graph pilot

## Context

The prefilter limited traversal to the known target and five retrieved entries. It could save work on larger catalogs, while also removing required nodes downstream.

## Options considered

- Follow every reviewed edge in the requested edition.
- Restrict traversal to the known target and a fixed BM25 candidate budget.

## Hypothesis

For a future implementation, prefiltering must cut paired end-to-end p95 by at least 20% while preserving complete edge-set recovery on the frozen evaluation. This threshold was written after the pilot. Its measured comparison cannot qualify the prefilter for promotion.

## Decision

Cut the prototype. The full-scope arm matched 8/8 complete sets and the prefilter matched 6/8. Paired p95 remained unmeasured.

## Consequences

The ranking receipt preserves its candidate budget and misses. Larger graph experiments require new independent catalog evidence and an ADR with a fixed budget before implementation. [Paired result](../ablations.md)
