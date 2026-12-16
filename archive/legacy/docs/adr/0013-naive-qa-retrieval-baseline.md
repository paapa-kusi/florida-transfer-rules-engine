# 0013 · Naive retrieval as a QA baseline

## Context

The Alienware inference milestone collected paired closed-book and BM25-context replies. Schema validity alone does not measure the effect of retrieved evidence on factual accuracy or safety.

## Options considered

- Use closed-book answers as the generation reference.
- Add top lexical hits to the prompt and measure the effect on the same questions.
- Add verification and controlled abstention as a separate future comparison.

## Hypothesis and decision

For any future retention decision, require at least a five percentage point improvement in fully accurate responses, a paired 95% interval excluding zero, no increase in unsafe affirmatives, and no more than 500 ms p95 overhead on the same workload. The existing runs predate this threshold and exclude retrieval selection from latency. Retain the closed-book and naive retrieval receipts as benchmark comparators. Cut the naive configuration as a product component. [Retrospective comparison](../copilot/qa-7b-8b-development.md) · [Ablation ledger](../ablations.md#naive-rag-development-comparison)

## Consequences

RAG can improve the answer while still overstating the evidence. The comparison neither promotes an unverified generator nor estimates the effect of the separate deterministic verifier.
