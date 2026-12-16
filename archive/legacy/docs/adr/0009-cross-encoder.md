# ADR 0009 · Keep cross-encoder reranking out of graph retrieval

## Context

A cross-encoder can score a question jointly with a candidate entry. Pairwise scoring adds CPU work that must improve evidence recovery to be worthwhile here.

## Options considered

- Rank the metadata-scoped subset with a cheap ranker.
- Rescore every admitted entry within the requested edition using a local MiniLM cross-encoder.

## Hypothesis

Cross-encoding must improve complete edge-set recovery by at least 5 percentage points over the resource-matched baseline without exceeding the preregistered end-to-end latency budget. This record describes the requirement retrospectively. The completed pilot was exploratory.

## Decision

Cut the experimental implementation and retain the paired comparison.

## Consequences

Both scoped BM25 and MiniLM recovered 6/8 complete sets. Their nDCG@5 scores were 0.8885 and 0.8897. MiniLM's warm rank-call median was 447.12 ms across 160 measurements on one machine. Candidate generation and full task latency are outside that timing comparison. [Ablation and runtime](../copilot/retrieval-ablation.md)
