# Alienware inference and free-tier readiness

The Windows Ollama endpoint was reached through the existing private route. Both requested comparison tags use Q4_K_M quantization. Keep-alive was ten minutes and the first-generation request timeout was seven minutes. Use an external first-call timeout for the runner as well if it is launched through another process.

## Scope and interpretation

The hardware probes repeat a fixed synthetic counting instruction. Each model has one first observation and five warm measurements, all with a 48-token generation cap and 2,048-token context. A warm p95 is the nearest-rank statistic and therefore the maximum of those five measurements. Residency is the model allocation Ollama reported after the warm requests. First-call GPU residency and whole-device memory were unmeasured.

The local QA runs use the existing 29-question public development split, pairing closed-book with naive BM25 retrieval at temperature zero and seed zero. Each model receives 58 requests and a 256-token output cap. Report schema validity, received token counts and wall time as operational measurements. Request latency covers the pin check, generation, and schema validation. Retrieval candidate selection takes place before that timing. The inference run measured schema validity. Two subsequent independent reviews scored answer correctness and unsafe affirmatives on the same cached outputs. [Development review](qa-7b-8b-development.md)

## Hardware probes

| Model | GPU residency reported | First wall time | Warm p50 / p95 | Warm decode median |
| --- | ---: | ---: | ---: | ---: |
| [qwen2.5:7b-instruct-q4_K_M](compute-receipts/windows-qwen2.5-7b.json) | 4.64 GB | 59.58 s | 1.270 / 1.320 s | 61.96 tokens/s |
| [llama3.1:8b-instruct-q4_K_M](compute-receipts/windows-llama3.1-8b.json) | 5.01 GB | 6.62 s | 1.049 / 1.053 s | 58.79 tokens/s |

## QA development run

| Model | Schema-valid, closed-book | Schema-valid, naive RAG | Call p50 / p95 | Output tokens |
| --- | ---: | ---: | ---: | ---: |
| Qwen2.5 7B | 29/29 | 29/29 | 2.708 / 4.347 s | 6,024 |
| Llama 3.1 8B | 29/29 | 29/29 | 1.384 / 3.040 s | 3,147 |

## Statute-only development diagnostic

An independent reviewer labeled six original questions against enacted provisions of the 2026 Florida Statutes before either model ran. The hosted packet contains only the original questions and fixed instructions. It contains no reference answers, supplied legal passages or student records. The review found unambiguous expected binary or numeric responses on these source-bound questions. [§1007.23](https://www.flsenate.gov/Laws/Statutes/2026/1007.23) · [§1007.24](https://www.flsenate.gov/Laws/Statutes/2026/1007.24) · [§1007.25](https://www.flsenate.gov/Laws/Statutes/2026/1007.25)

| One closed-book run per question | Schema-valid | Exact | Outcome |
| --- | ---: | ---: | --- |
| Qwen3.5 4B on Alienware, 256-token cap | 6/6 | 0/6 | Six abstentions |
| Gemini 4 Hydrogen via the Gemini Developer API, 256-token cap | 0/6 | 0/6 | Six `MAX_TOKENS` results. All reported 256 thought tokens with no visible answer. |
| Gemini 4 Hydrogen, 1,024-token follow-up | — | — | First request returned HTTP 503 and was marked unresolved. Five requests were withheld. |
| Gemini 4 Hydrogen, 1,024-token retry with bounded backoff | 6/6 | 4/6 | Seven dispatches. One HTTP 503 recovered on retry. |

The free-tier model metadata lookup returned HTTP 200. The owner identified the key as free-tier and billing was not independently inspected. The six completed transport responses replayed from the local cache without any transport call. The original follow-up increased the token allowance and stopped on HTTP 503. The later run kept the same question packet, schema, model, LOW thinking, and 1,024-token cap. It used a separate cache and allowed up to three dispatches per prompt on HTTP 429 or 503, with exponential backoff, jitter, a three-request-per-minute cap, and a 120-second request timeout. Retry support and the budget changed together relative to the original 256-token run. The observed improvement is a diagnostic comparison. It does not isolate the effect of either change. Cache replay returned all six completed results with no API calls. None of these results supports generalization from the six authored probes, a held-out result, or keeping a new component. The 256-token cap also does not equalize visible output budget because Gemini counted its thought tokens inside the cap. [Gemini thinking and token limits](https://aistudio.google.com/docs/thinking)

| Frozen diagnostic input or receipt | SHA-256 |
| --- | --- |
| Source question packet | `3a22c4cc9ffdf173f4dc00028db6785be610cc8d18de7955125e01199bd75fe2` |
| Independently labeled reference, pinned before inference | `2b331eb24efeb25737b9a9e2a71a0d346461baddac6ab14790c192207626c1d0` |
| Approved outbound prompt packet | `b6368d61590d16917cf7967da310431b588e05bb6b665ae5d5ef0ed1bf065cf5` |
| Gemini 256-token prediction seal | `bb68c66ba0e03c5018d906cffb0db890d12874731fe30dc790328d1a8060a1de` |
| Gemini 1,024-token retry prediction seal | `8a5836f361da0863547ae69e39bc18d0979a5cbad013fde2dab61a716aec631e` |
| Windows 4B prediction seal | `3de34a841ba5b50f9829072a4eea6dd57f03ffa29e474e1c7434e58fd828a0f3` |

The successful retry batch recorded 2,138 prompt, 2,251 thought and 208 visible output tokens on the six completed replies. End-to-end p50/p95 was 52.28/111.61 seconds, including retry latency. The nearest-rank p95 is the maximum of six. Exact agreement was 4/6 (descriptive 95% Wilson interval 30.0–90.3%). The full FAQ cohort remained local. No new held-out score was computed. SSH and training remained outside this inference milestone. [Compute plan](zero-cost-compute.md) · [Ablation merge gate](../adr/0010-ablation-merge-gate.md)
