# Transfer Copilot model card

## Intended use

Find public Florida transfer policy evidence and show where a term-specific check is supported or unresolved. The language model may select a passage. The existing typed verifier decides only the questions and fact types its registry covers. Retrieved text and model output cannot introduce policy claims, execute tools, or supply citation authority. A visible policy passage describes a rule. It does not confirm an individual credit award.

## Models and data

| Component | Version and role |
| --- | --- |
| Embedding baseline | Nomic Embed Text v1.5, Apache-2.0, local Ollama manifest `0a109f422b47e3a30ba2b10eca18548e944e8a23073ee3f3e947efcf3c45e59f`. The run prefixes query and passage inputs separately. |
| Local generation | Qwen2.5 7B via Ollama, Apache-2.0, manifest `845dbda0ea48ed749caafd9e6037047aa19acfcfd82e704d7ca97d631a0b697e`. The development runner uses temperature zero and a fixed seed. |
| Local research baseline | Qwen2.5 Coder 3B via Ollama, Qwen Research license, manifest `f72c60cabf6237b07f6e632b2c48d533cef25eda2efbd34bed21c5e9c01e6225`. Used for the local pilot comparison only. |
| Authority | A curated Florida registry with typed scope, term roles, dates and controlling clauses. The exact verifier is used for rendered typed decisions. |
| Evidence pilot | 66 public-source questions, 16 university sources and 68 attributed paraphrases. No student records or raw catalog text are published. |

See the [source inventory](data-inventory.md), the [pilot data protocol](../../benchmarks/copilot/qa/README.md), and the [Nomic model documentation](https://huggingface.co/nomic-ai/nomic-embed-text-v1.5) · [Qwen2.5 7B license](https://huggingface.co/Qwen/Qwen2.5-7B-Instruct/blob/main/LICENSE) · [Qwen Coder model card](https://huggingface.co/Qwen/Qwen2.5-Coder-3B-Instruct).

## Development retrieval

On 29 questions from the frozen development split, a hit means at least one top-ranked passage is from a source page named independently by both labelers. All methods search the same 68 paraphrases. The evidence index includes pages that originated the questions. These figures describe page retrieval on a small, curated development set, with no assessment of answer correctness, citation exactness, or safety.

| Method | Top 1, Wilson 95% interval | Top 5, Wilson 95% interval |
| --- | ---: | ---: |
| BM25 | 20/29 (50.8–82.7%) | 27/29 (78.0–98.1%) |
| Nomic embeddings | 25/29 (69.4–94.5%) | 29/29 (88.3–100%) |
| Reciprocal-rank fusion | 24/29 (65.5–92.4%) | 28/29 (82.8–99.4%) |

Intervals describe the individual rows and do not adjust for related questions sharing a source. The local encode batch took 14.192 seconds. It combined the development questions and passage pool and is not per-query latency. [Machine-readable result](qa-retrieval-dev.json)

## Coverage and limitations

The pilot covers four public universities and does not measure performance at smaller receiving institutions or for private, international, or military credit. Some cases draw from curriculum rules or deliberately ask about missing evidence. Count these separately from paraphrases of published questions. The exact runtime retrieves only known program and catalog-year metadata. The pilot evidence includes undated policy materials and is available for page retrieval experiments rather than authority for a past catalog. Historical decisions require the matching edition or capture.

The course equivalency benchmark has no admitted corpus, explicit negatives, or trained model. The [pilot holdout](qa-retrieval-holdout.md) measures retrieval only and has no verified end-to-end scores. A comparison with frontier services, an advisor audit, and analysis by institution or program are pending.

## Local generation pilot

With the runner pinned at `01aa1f3`, the Qwen2.5 model generated both arms for the first eight ordered development questions. All eight are from UF. Both arms returned valid response objects for all eight. This pilot measures the response disposition against the shared label and wall-clock generation latency on one machine.

| Method | Disposition agreement, Wilson 95% interval | p50 | p95 |
| --- | ---: | ---: | ---: |
| Closed book | 1/8 (2.2–47.1%) | 17.792 s | 23.992 s |
| Naive RAG | 3/8 (13.7–69.4%) | 22.921 s | 27.648 s |

Both arms abstained on six questions. The scores count the declared answer, clarify, or abstain state. They leave correctness of the accompanying text and citations unmeasured. The two p95 values are nearest-rank estimates and equal their respective sample maxima at this sample size. The run used no paid provider calls. [Aggregate receipt](qa-generation-dev.json)

The separate [local holdout comparison](qa-baseline-holdout.md) used Qwen2.5 Coder 3B on 37 frozen questions. It reports declared response states and latency independently of claim quality. The live typed CLI defaults to the Apache-licensed 7B model.
