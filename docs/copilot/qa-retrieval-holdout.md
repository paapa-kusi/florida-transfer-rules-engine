# Held-out source-page retrieval

The frozen 37-question public pilot measured retrieval from the same 68 evidence clauses for three rankers. Nomic embeddings and hybrid fusion each retrieved the expected page on two more questions than BM25 at rank one. All three methods hit 35 of 37 at rank five, with different misses. [Aggregate score](qa-retrieval-holdout.json)

| Method | Hit@1 | Hit@5 |
| --- | ---: | ---: |
| BM25 | 29/37 | 35/37 |
| Nomic embeddings | 31/37 | 35/37 |
| Hybrid fusion | 31/37 | 35/37 |

A hit requires one of the independently adjudicated reference source pages in the first one or five ranked clauses. A clause inherits its page from the frozen corpus. Multiple clauses from a single page occupy their original ranks. For cases with multiple reference pages, a match on any page counts. These measurements cover page retrieval. Claim support, evidence sufficiency, answer correctness, and answer safety require separate assessment.

| Depth | First vs. second method | First only | Second only | Second minus first, percentage points | Paired 95% interval, percentage points |
| --- | --- | ---: | ---: | ---: | ---: |
| 1 | BM25 vs. Nomic | 2 | 4 | +5.4 | [−10.3, +20.5] |
| 1 | BM25 vs. hybrid | 2 | 4 | +5.4 | [−5.7, +17.4] |
| 1 | Nomic vs. hybrid | 1 | 1 | 0.0 | [−10.0, +5.9] |
| 5 | BM25 vs. Nomic | 2 | 2 | 0.0 | [−6.3, +7.1] |
| 5 | BM25 vs. hybrid | 1 | 1 | 0.0 | [−9.7, +6.5] |
| 5 | Nomic vs. hybrid | 1 | 1 | 0.0 | [−10.0, +5.9] |

The paired percentile bootstrap drew 10,000 samples from seven connected components of the documented question source groups, resampling each component with its cases and all three methods together. Rates weight individual questions within each draw. Cluster sizes ranged from one to eleven questions. Every interval includes zero, and the small number of source groups limits precision.

## Review and replay

The blind ranker froze its prediction file before the reviewer used adjudicated citations. While identifying the label path and schema, the reviewer saw claim overrides embedded in the seal writer after the prediction freeze. The scorer uses only the reference case IDs and citation-to-page mappings. It verifies the independently confirmed seal and prediction digests, the prediction receipt, the manifest and its three corpus artifacts, and the exact 37 prediction IDs before reading sealed references. The local sealed references and raw prediction files are excluded from the aggregate.

From the repository root with the original local files, replay the scorer with the confirmed pins.

```sh
python3 -B -m benchmarks.copilot.score_retrieval \
  --seal build/copilot/qa-adjudicated/pilot-seal.json \
  --seal-sha256 47f260b29ed841765f21b941f4885f88d5ee022b5490fc88b25bbcf32f6324b8 \
  --predictions build/copilot/qa-pilot-37-retrieval-predictions.json \
  --prediction-sha256 57041c9a91d0b54328ca52c59ba86aa3839614092246cedb90e6521d12c72e1a \
  --receipt build/copilot/qa-pilot-37-retrieval-receipt.json \
  --labels build/copilot/qa-adjudicated/labels.jsonl \
  | diff - docs/copilot/qa-retrieval-holdout.json
```

Corpus validation covered 66 questions, 16 sources, and 68 clauses. Synthetic checks exercised exact page matches, transitive source-group clustering, and rejection of changed prediction bytes before label access. Radon 6.0.1 measured a maximum cyclomatic complexity of 6 for the scorer. The next evaluation is human review of independently frozen QA answers against the claim and citation criteria.
