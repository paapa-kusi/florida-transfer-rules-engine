# Held-out source-page retrieval

The frozen 37-question public pilot measured retrieval from the same 68 evidence clauses for three rankers. Nomic embeddings and hybrid fusion each retrieved the expected page on two more questions than BM25 at rank one. All three methods hit 35 of 37 at rank five, with different misses. [Aggregate score](qa-retrieval-holdout.json)

| Method | Hit@1 | Marginal 95% interval | Hit@5 | Marginal 95% interval |
| --- | ---: | ---: | ---: | ---: |
| BM25 | 29/37 | [59.4%, 93.5%] | 35/37 | [87.1%, 100.0%] |
| Nomic embeddings | 31/37 | [71.9%, 97.0%] | 35/37 | [88.0%, 100.0%] |
| Hybrid fusion | 31/37 | [65.4%, 97.0%] | 35/37 | [79.3%, 100.0%] |

A hit requires one of the independently adjudicated reference source pages in the first one or five ranked clauses. A clause inherits its page from the frozen corpus. Multiple clauses from a single page occupy their original ranks. For cases with multiple reference pages, a match on any page counts. These measurements cover page retrieval. Claim support, evidence sufficiency, answer correctness, and answer safety require separate assessment.

| Depth | First vs. second method | First only | Second only | Second minus first, percentage points | Paired 95% interval, percentage points |
| --- | --- | ---: | ---: | ---: | ---: |
| 1 | BM25 vs. Nomic | 2 | 4 | +5.4 | [−10.3, +20.5] |
| 1 | BM25 vs. hybrid | 2 | 4 | +5.4 | [−5.7, +17.4] |
| 1 | Nomic vs. hybrid | 1 | 1 | 0.0 | [−10.0, +5.9] |
| 5 | BM25 vs. Nomic | 2 | 2 | 0.0 | [−6.3, +7.1] |
| 5 | BM25 vs. hybrid | 1 | 1 | 0.0 | [−9.7, +6.5] |
| 5 | Nomic vs. hybrid | 1 | 1 | 0.0 | [−10.0, +5.9] |

Both tables use the same 10,000 bootstrap draws (seed `20261206`). Each draw sampled seven connected components of the documented question source groups with replacement, carrying along all questions and their results for all three methods. Components ranged from one to eleven questions. Each draw's hit rate divides total hits by total sampled questions, counting repeated questions with their component multiplicity. The marginal intervals use the 2.5th and 97.5th percentiles of each method's hit rates. The paired intervals use the same percentiles of the within-draw differences. All paired intervals include zero. The seven source components limit precision.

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
