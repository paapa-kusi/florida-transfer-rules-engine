# ADR 0003 · Embedded catalog prerequisite graph

## Context

A catalog entry can name courses whose own prerequisites are documented elsewhere. A one-entry lookup misses that evidence. Course codes can recur across institutions and editions, so any expansion must use one explicit, reviewed catalog edition.

## Options considered

- Return the target entry only. The fastest baseline measures how much evidence a direct lookup omits.
- Search all entries lexically and traverse the retrieved subset. This uses the same admitted entries and limits how many entries can support the answer.
- Use a scoped adjacency map to follow course links. This can enumerate all reachable reviewed links and identify missing entries.
- Use FalkorDB or Neo4j. Both support richer cross-institution queries. Neither is required to traverse this small, read-only slice.

## Hypothesis

Full traversal should improve complete edge-set recovery by at least 10 percentage points over direct retrieval on an unseen multi-catalog evaluation, within a preregistered paired latency budget. This record describes the requirement retrospectively. The completed pilot was exploratory.

## Decision

The exploratory trial evaluated a scoped, in-memory adjacency map. Cut the implementation after the edition-level paired interval included zero. [Paired result](../ablations.md) Report the union of supported dependencies. Retain the source, alternative grouping, grades, and restrictions in the underlying rules. When an entry is absent, report a missing evidence boundary. Keep transfer equivalency, prerequisite satisfaction, and semester scheduling outside this operation.

## Consequences

The ablation must compare complete edge recovery against direct lookup and a bounded lexical baseline on the same source-backed prompts. A graph win over direct lookup alone does not establish a win over a tuned retrieval system. This slice stores course codes and factual metadata, with no transcript data. Richer relationships and external database operations require new evidence and a separate comparison.
