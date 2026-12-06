# ADR 0007 · Do not add dense or hybrid ranking to graph expansion

## Context

Exact course codes work well with lexical ranking, but semantic rankers may help when names vary. This slice measures only prerequisite graph evidence after the target code is known.

## Options considered

- Use BM25 over codes.
- Rank with local Nomic document and question embeddings.
- Fuse BM25 and dense ranks by reciprocal rank.

## Hypothesis

Dense ranking must improve complete edge-set recovery by at least 5 percentage points over BM25, and reciprocal-rank fusion must improve it by at least 5 points over dense ranking, within the same resource budget. This record describes the requirement retrospectively. The completed pilot was exploratory.

## Decision

Cut the experimental catalog implementations and retain the recorded ranks. The graph can follow validated course identifiers directly. The existing FAQ retrieval benchmark retains its separate model comparison.

## Consequences

On eight supported graph probes, scoped BM25, dense and hybrid all recovered six complete edge sets. Dense and hybrid raised nDCG@5 from 0.8885 to 0.9219 and 0.9313. This did not recover any extra complete chains. The full graph retained the result of eight complete chains without any model. [Ablation](../copilot/retrieval-ablation.md)
