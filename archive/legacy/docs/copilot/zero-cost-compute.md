# Zero-cost inference evaluation

The budget is $0 in marginal provider charges. Prepare and validate evidence, retrieval, and evaluation code on the Mac. Keep model downloads and administration on the Windows host. The measurements below are hardware probes using a short synthetic counting prompt. They do not measure answer quality.

## Compute placement

| Runtime | Work |
| --- | --- |
| Alienware RTX 2070, 8 GB VRAM | Run all repeated evaluations, paired ablations, the final leave-one-out study, local 7–9B Q4 comparisons, and standard equivalency bi-encoder and cross-encoder training in fp16 here. Keep paired arms on this host. |
| Free Colab T4, 16 GB if allocated | Overflow for a pinned quantized 13–14B open model or an eligible larger-batch training job. A T4 has 16 GB VRAM. If Windows is unavailable and GPU compute is the only remaining blocker, start an eligible Colab job as a separate run. Keep its receipts separate from Windows results. |
| Intel Mac | Source preparation, local development checks, harness, CI, and small-model probes. |

Treat the free GPU allocation as conditional. Use one interactive Colab session at a time, cap the project at three GPU-hours including restarts, and terminate the runtime when finished. Save durable, approved checkpoints at completed batches. Bind the checkpoint and output cache to the model, fixture, code revision, and decoding settings. Resume from validated completed requests or a complete training checkpoint. Record allocated hardware, elapsed GPU session time and the actual charge. Never assume the notebook filesystem survives a disconnect. [Colab resource limits and restrictions](https://research.google.com/colaboratory/faq.html#resource-limits) · [NVIDIA T4 specifications](https://www.nvidia.com/en-us/data-center/tesla-t4/)

## Measured hardware probes

| Host and model | Warm samples | Decode tokens/s | Warm p50 / p95 wall time | First observed wall time |
| --- | ---: | ---: | ---: | ---: |
| Mac CPU, Qwen2.5 7B | 0 | 3.02 on one request | Unmeasured | 29.27 s |
| Windows GPU, Llama 3.2 3B Q4_K_M | 5 | 115.29 warm median | 1.000 / 1.042 s | 14.55 s |
| Windows GPU, Qwen3.5 4B Q4_K_M | 5 | 72.48 warm median | 0.995 / 1.440 s | 9.11 s |

Each request generated 48 tokens. We report Ollama decode throughput separately from wall time, which covers prompt processing, loading when reported, and the private network round trip on Windows. Windows p95 uses nearest rank, which is the maximum in five trials. Ollama reported full VRAM residency for both Windows models. Their twelve requests occupied 33.97 seconds of request wall time, equivalent to 0.0094 hours. GPU active time, electricity and training time were unmeasured. No paid requests were made. The two public development QA questions subsequently returned valid structured responses in three of four mode/question combinations. The remaining response failed validation. This was a schema smoke and used no adjudication labels. [Mac receipt](compute-receipts/mac-cpu.json) · [Windows receipt](compute-receipts/windows-gpu.json)

The Windows Ollama server now contains the pinned `qwen2.5:7b-instruct-q4_K_M` and `llama3.1:8b-instruct-q4_K_M` model tags. Both were verified fully resident in GPU memory after the warm probes. The Windows endpoint remains on the private route. [Model pins, timings and development QA results](alienware-inference.md) · [Ollama GPU residency and network settings](https://docs.ollama.com/faq)

## Comparison protocol

| Evaluation arm | State |
| --- | --- |
| System-1 rules or earned graph component | Existing verifier available. The catalog graph pilot was cut. Paired real-question accuracy and latency remain unmeasured. |
| Windows 7–9B Q4 | Two verified Q4 models ran hardware and paired QA development probes. [Results](alienware-inference.md) |
| Colab T4 quantized 13–14B open model | Overflow candidate. Runtime, model fit, and GPU availability remain unverified. |
| Gemini free-tier API | Gemini 4 Hydrogen metadata and six closed-book statute prompts tested using the owner's free-tier key. The primary QA cohort remains outside hosted evaluation. [Diagnostic](alienware-inference.md#statute-only-development-diagnostic) |
| Claude via Claude Code headless, subscription | The installed CLI reports an active first-party Max subscription. Pending confirmation that Extra Usage is off and that the outbound packet is cleared. |
| Transfer Copilot | Full-system paired accuracy, safety and cost per task remain unmeasured. |

Gemini 4 Hydrogen lists standard input and output as free on the Free tier, with paid rates on billing-enabled projects. Verify the exact model, active model-specific request and token limits, and disabled billing before sending an approved packet. The unpaid terms permit model improvement and human review of submitted content. The public pilot records citations and factual paraphrases. The receipts do not establish authorization for hosted submission. Prepare a separate packet with documented rights for those provider terms. Keep private gold, student data, publisher text and local paths out of hosted requests. [Google pricing](https://aistudio.google.com/docs/models/gemini-4-hydrogen#pricing) · [Google unpaid terms](https://ai.google.dev/gemini-api/terms) · [Google rate limits](https://ai.google.dev/gemini-api/docs/rate-limits)

Google's introductory notebook documents `from google.colab import ai`, `ai.list_models()`, and text generation in public preview, with free users eligible for a subset of models. Google's November 2025 announcement extended keyless access to free users with monthly limits and no numeric allowance. A current free-account model roster, numeric request quota, and stable model/usage reporting for this preview are unverified. Colab's general generative-AI data FAQ describes improvement use and possible human review of prompts and outputs. Its terms also apply the conditions of any connected service. Keep the AI Studio free API as the primary Gemini comparator. Evaluate the Colab route separately only if a free-account check establishes the model and limits and the exact outgoing inputs are cleared. [Python library introduction](https://github.com/googlecolab/colabtools/blob/main/notebooks/Getting_started_with_google_colab_ai.ipynb) · [Colab free-tier announcement](https://medium.com/google-colab/all-colab-users-now-get-access-to-gemini-and-gemma-models-via-colab-python-library-at-no-cost-a392599977c4) · [Colab data FAQ](https://research.google.com/colaboratory/faq.html) · [Colab terms](https://research.google.com/colaboratory/tos_v6.html)

Anthropic documents first-party CLI headless calls under the signed-in owner's plan for ordinary individual usage. Confirm disabled Extra Usage before any request, and pause on account quota limits. Use an empty working directory, safe mode, no tools, explicit empty MCP configuration, and a fixed system prompt. Use subscription authentication and record the CLI version and resolved model. The installed bare mode requires API-key authentication, so it is unsuitable for this arm. Report this measurement as **Claude via Claude Code headless, subscription**. [Anthropic subscription guidance](https://support.claude.com/en/articles/15036540-use-the-claude-agent-sdk-with-your-claude-plan) · [Anthropic legal guidance](https://code.claude.com/docs/en/legal-and-compliance) · [CLI options](https://code.claude.com/docs/en/cli-reference)

Freeze the common cases, prompt bytes, modes, output envelope, token budgets, and adjudication references before executing. For each accepted hosted request, retain its response under a request digest that includes the model, parameters and replicate ID. Play back a valid receipt on reruns. Back off with jitter only after explicit retriable rejections, and preserve ambiguous submissions for review before another attempt. Use closed-book and the same released context for the paired retrieval comparison. Preserve refused, invalid and incomplete responses in the fixed denominator. Report correctness, unsafe positives, per-task token usage, request wall time, and actual marginal charges separately. [Ablation merge gate](../adr/0010-ablation-merge-gate.md)
