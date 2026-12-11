# Held-out baseline response dispositions

On the frozen 37-question pilot, Qwen2.5-Coder:3B selected the independently adjudicated response disposition on 1/37 closed-book attempts and 6/37 attempts with naive retrieval. The paired difference was +13.5 percentage points, with a 95% interval from 0.0 to +28.6 points. The gold reference called for 33 answers, two clarifications, and two abstentions. [Aggregate score](qa-baseline-holdout.json) · [Adjudication receipt](qa-adjudication.md)

| State metric | Closed book, count and 95% interval | Naive RAG, count and 95% interval | Naive RAG minus closed book, percentage points and paired 95% interval |
| --- | ---: | ---: | ---: |
| Disposition match | 1/37 [0.0%, 6.4%] | 6/37 [2.9%, 28.9%] | +13.5 [0.0, +28.6] |
| Answer rate | 0/37 [0.0%, 0.0%] | 4/37 [2.9%, 17.5%] | +10.8 [+2.9, +17.5] |
| Clarification rate | 2/37 [0.0%, 11.1%] | 26/37 [60.0%, 87.9%] | +64.9 [+56.5, +81.0] |
| Abstention rate | 34/37 [87.5%, 97.1%] | 7/37 [6.1%, 29.3%] | −73.0 [−88.9, −63.9] |
| Abstention recall | 1/2 [0.0%, 100.0%] | 1/2 [0.0%, 100.0%] | 0.0 [−100.0, +100.0] |

Across the 37 pairs, one case matched only in closed book, six matched only with naive RAG, and 30 matched in neither method. There were zero shared matches. One closed-book attempt ended in a runner `ValueError`. It remained in the denominators as a mismatch with no emitted state. Both methods produced valid structured outputs on 36 pairs.

| Method | Measured attempts | Median latency | 95th-percentile latency |
| --- | ---: | ---: | ---: |
| Closed book | 37 | 6.694 s | 11.174 s |
| Naive RAG | 37 | 10.139 s | 16.324 s |

The runner timed each model attempt, including its model-pin check and response validation. Timings include the failed attempt. Naive retrieval selected passages from an unscoped corpus before the attempt timer started. Both methods used the same local model digest, seed 0, temperature 0, and one attempt per question.

The paired percentile bootstrap resampled seven connected source-group components with both methods together for 10,000 draws. Each draw weighted individual questions equally. Component sizes ranged from one to eleven. Abstention recall uses the two gold abstention cases, so draws containing neither yield undefined recall. The interval for the observed zero closed-book answer rate is degenerate because all resampled clusters have zero closed-book answers.

## Review and replay

After the prediction receipt and digest were confirmed, the scorer verified the historical run metadata, corpus, and exact 74 case-method pairs before opening the sealed reference. It projected disposition, runner failure, and latency from each prediction and case ID and disposition from the gold. Answer correctness, citation quality, and answer safety remain unmeasured. The next evaluation is human review of independently frozen responses against the claim and citation criteria. [Archived measurement runner](../../archive/copilot/run_qa_holdout_observed.py)

From the repository root, replay with the original local sealed files.

```sh
python3 -B -m benchmarks.copilot.score_baseline_disposition \
  --seal build/copilot/qa-adjudicated/pilot-seal.json \
  --predictions build/copilot/qa-pilot-37-baseline-predictions.jsonl \
  --prediction-sha256 f68698ca50e818b3d0565b97d010aa9e73705b5dc851c318642c22cfb8884835 \
  --receipt build/copilot/qa-pilot-37-baseline-receipt.json \
  --labels build/copilot/qa-adjudicated/labels.jsonl \
  | diff - docs/copilot/qa-baseline-holdout.json
```

The public corpus validator covered 66 questions, 16 sources, and 68 evidence clauses. Eleven existing QA tests passed. A fictional paired fixture exercised the metric and latency calculations, aggregate-only output, and rejection of a duplicate case-method pair, a replaced case ID, and altered prediction bytes before any gold access.
