# Catalog retrieval ablation

Eight visible questions target known courses in two archived catalog editions. A ninth asks for an edition outside the reviewed subset. All variants use the same 21 factual course-entry records and retrieve at most five. The relevance label is a course entry that supplies at least one reference prerequisite edge for the question. The scorer counts rank-one and rank-five hits, truncated reciprocal rank and nDCG, then traces edges in the ranked subset plus the known target. This development set was previously used to measure the graph. It does not measure generalization or model accuracy on student questions. [Dataset and caveats](planner-evidence.md)

## Results

| Variant | Exact scope filter | Hit@1 | Hit@5 | MRR@5 | nDCG@5 | Complete edge sets | Out-of-edition probe returned hits |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| BM25 | Off | 7/8 | 8/8 | 0.9375 | 0.7999 | 5/8 | 1/1 |
| BM25 | On | 8/8 | 8/8 | 1.0000 | 0.8885 | 6/8 | 0/1 |
| Nomic dense | Off | 8/8 | 8/8 | 1.0000 | 0.8301 | 5/8 | 1/1 |
| Nomic dense | On | 8/8 | 8/8 | 1.0000 | 0.9219 | 6/8 | 0/1 |
| Reciprocal-rank hybrid | Off | 8/8 | 8/8 | 1.0000 | 0.8822 | 5/8 | 1/1 |
| Reciprocal-rank hybrid | On | 8/8 | 8/8 | 1.0000 | 0.9313 | 6/8 | 0/1 |
| BM25 with context header | On | 8/8 | 8/8 | 1.0000 | 0.8713 | 6/8 | 0/1 |
| Nomic dense with context header | On | 8/8 | 8/8 | 1.0000 | 0.9341 | 6/8 | 0/1 |
| Hybrid with context header | On | 8/8 | 8/8 | 1.0000 | 0.9240 | 6/8 | 0/1 |
| ColBERT Small | On | 7/8 | 8/8 | 0.9000 | 0.7703 | 5/8 | 0/1 |
| MiniLM cross-encoder | On | 8/8 | 8/8 | 1.0000 | 0.8897 | 6/8 | 0/1 |

The factual header adds institution and edition before the codes. Without exact scope filtering, each header variant still suggested evidence from other editions for the unsupported question. Eligibility remains orthogonal to recall. The full reviewed graph recovered 8/8 complete edge sets within exact scope and withheld the unavailable edition. On this slice, retain scope filtering and direct graph traversal. Leave headers, dense fusion, ColBERT and the cross-encoder out of the graph's decision path. [All ranked source IDs](../../benchmarks/planner/retrieval-results.json) · [Architecture decisions](../adr/README.md)

The Wilson 95% intervals for complete edge sets are [30.6%, 86.3%] for 5/8, [40.9%, 92.9%] for 6/8 and [67.6%, 100.0%] for 8/8. These are descriptive counts from overlapping questions. The single unavailable edition probe demonstrates the specified behavior without estimating its population rate. Retrieval of a wrong edition measures candidates shown to the next stage. It does not assert that a student received an incorrect answer.

## Local performance

Both late rankers used the scoped pool of 16 UF or five FSU documents. MiniLM scored every entry in the pool. It is a full-pool reranking experiment. ColBERT pre-encoded the documents and compared query and document token vectors with MaxSim. Its 32-position query setting truncated all eight supported prompts, including space for three special tokens. No post-result configuration tuning was done.

| CPU model | Warm ranked calls | p50 | p95 | Setup |
| --- | ---: | ---: | ---: | --- |
| [Answer.AI ColBERT Small](https://huggingface.co/answerdotai/answerai-colbert-small-v1) | 160 | 33.86 ms | 44.73 ms | 673.92 ms session, 569.51 ms for indexing |
| [MiniLM cross-encoder](https://huggingface.co/cross-encoder/ms-marco-MiniLM-L6-v2) | 160 | 447.12 ms | 567.45 ms | 346.23 ms session |

Measurements used a local Intel i9-9880H CPU, one ONNX Runtime thread, and interpolated percentiles. Each warm call includes query encoding and ranking, with documents pre-encoded only for ColBERT. Setup, unavailable scope, citation verification and generation are outside the warm timings. Neither trial incurred a hosted inference charge. Energy and end-to-end task cost are unmeasured. [Runtime and model hashes](../../benchmarks/planner/retrieval-results.json)

## Reproduce

```sh
python3 -B -m benchmarks.planner.retrieval --check
```

This checks the frozen input hashes and re-scores recorded ranks, and independently runs both BM25 variants. No external services or model weights are needed in CI. With an existing local Ollama service and the pinned Nomic model, use `--local-nomic` and optionally `--context-headers` to regenerate those ranks.

To regenerate the late ranks, put the four exact assets listed in [the pinned model manifest](../../benchmarks/planner/late-models.json) under `build/copilot/late-interaction` with the same relative paths. In an isolated local environment install `onnxruntime==1.23.2`, `numpy==2.4.6` and `tokenizers==0.22.2`. Run `python3 -B -m benchmarks.planner.run_late --trials 20`. The runner verifies model bytes before loading them, uses the CPU runtime, and only reads the checked-in public factual annotations and questions.
