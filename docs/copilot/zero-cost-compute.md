# Zero-cost inference evaluation

The budget is $0 in marginal provider charges. Keep Mac work on evidence processing, development, and small models. Run 7–9B bulk QA on Windows with quantized weights. Use the established private inference route, and keep model downloads and administration on the Windows host. The Mac and Windows measurements below are hardware probes using a short synthetic counting prompt. They do not measure answer quality.

## Measured hardware probes

| Host and model | Warm samples | Decode tokens/s | Warm p50 / p95 wall time | First observed wall time |
| --- | ---: | ---: | ---: | ---: |
| Mac CPU, Qwen2.5 7B | 0 | 3.02 on one request | Unmeasured | 29.27 s |
| Windows GPU, Llama 3.2 3B Q4_K_M | 5 | 115.29 warm median | 1.000 / 1.042 s | 14.55 s |
| Windows GPU, Qwen3.5 4B Q4_K_M | 5 | 72.48 warm median | 0.995 / 1.440 s | 9.11 s |

Each request generated 48 tokens. We report Ollama decode throughput separately from wall time, which covers prompt processing, loading when reported, and the private network round trip on Windows. Windows p95 uses nearest rank, which is the maximum in five trials. Ollama reported full VRAM residency for both Windows models. Their twelve requests occupied 33.97 seconds of request wall time, equivalent to 0.0094 hours. GPU active time, electricity and training time were unmeasured. No paid requests were made. The two public development QA questions subsequently returned valid structured responses in three of four mode/question combinations. The remaining response failed validation. This was a schema smoke and used no adjudication labels. [Mac receipt](compute-receipts/mac-cpu.json) · [Windows receipt](compute-receipts/windows-gpu.json)

The Windows inventory contains Qwen3.5 4B and Llama 3.2 1B/3B. It has no installed 7–9B tag. The next Windows benchmark uses the installed digest after the host owner pulls `qwen2.5:7b` and `llama3.1:8b`. Check quantization and VRAM residency before any bulk run. Keep the endpoint private. [Ollama GPU residency and network settings](https://docs.ollama.com/faq)

## Comparison protocol

| Evaluation arm | State |
| --- | --- |
| System-1 rules or earned graph component | Existing verifier available. The catalog graph pilot was cut. Paired real-question accuracy and latency remain unmeasured. |
| Windows 7–9B Q4 | Pending model installation. The smaller-model timings above are engineering probes. |
| Gemini free-tier API | Candidate Gemini 4 Hydrogen. Pending a non-billing project, key in the local environment, and an approved outbound packet. |
| Claude via Claude Code headless, subscription | The installed CLI reports an active first-party Max subscription. Pending confirmation that Extra Usage is off and that the outbound packet is cleared. |
| Transfer Copilot | Full-system paired accuracy, safety and cost per task remain unmeasured. |

Gemini 4 Hydrogen lists standard input and output as free on the Free tier, with paid rates on billing-enabled projects. Verify the exact model, active model-specific request and token limits, and disabled billing before sending an approved packet. The unpaid terms permit model improvement and human review of submitted content. The public pilot records citations and factual paraphrases. The receipts do not establish authorization for hosted submission. Prepare a separate packet with documented rights for those provider terms. Keep private gold, student data, publisher text and local paths out of hosted requests. [Google pricing](https://aistudio.google.com/docs/models/gemini-4-hydrogen#pricing) · [Google unpaid terms](https://ai.google.dev/gemini-api/terms) · [Google rate limits](https://ai.google.dev/gemini-api/docs/rate-limits)

Anthropic documents first-party CLI headless calls under the signed-in owner's plan for ordinary individual usage. Confirm disabled Extra Usage before any request, and pause on account quota limits. Use an empty working directory, safe mode, no tools, explicit empty MCP configuration, and a fixed system prompt. Use subscription authentication and record the CLI version and resolved model. The installed bare mode requires API-key authentication, so it is unsuitable for this arm. Report this measurement as **Claude via Claude Code headless, subscription**. [Anthropic subscription guidance](https://support.claude.com/en/articles/15036540-use-the-claude-agent-sdk-with-your-claude-plan) · [Anthropic legal guidance](https://code.claude.com/docs/en/legal-and-compliance) · [CLI options](https://code.claude.com/docs/en/cli-reference)

Freeze the common cases, prompt bytes, modes, output envelope, token budgets, and adjudication references before executing. For each accepted hosted request, retain its response under a request digest that includes the model, parameters and replicate ID. Play back a valid receipt on reruns. Back off with jitter only after explicit retriable rejections, and preserve ambiguous submissions for review before another attempt. Use closed-book and the same released context for the paired retrieval comparison. Preserve refused, invalid and incomplete responses in the fixed denominator. Report correctness, unsafe positives, per-task token usage, request wall time, and actual marginal charges separately. [Ablation merge gate](../adr/0010-ablation-merge-gate.md)
