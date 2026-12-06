# Frontier QA comparison protocol

The active budget is $0. See the [local and free compute plan](zero-cost-compute.md). The paid scenario below is a historical estimate, and it was declined.

The free runs use public questions and factual paraphrases on the local machine. Before a hosted comparison, freeze the adjudicated cohort, approved outgoing question and passage byte digests, code revision, tool permissions, model identifier and API settings. Send only paraphrased question text and permitted public evidence. Keep labels, real applicant records, raw documents and local traces out of requests.

Use two baselines per provider on the same questions. Closed-book gets the question alone and can answer from model knowledge. Naive RAG gets the question with its five lexical passages, without year or program filtering. Disable provider tools and retries by default. Use the same response disposition, text, and offered-clause-ID schema across methods. Preserve requested and returned model IDs, the documented API version, stop reason, original response, token usage, latency and cost. Record live aliases as provider versions when no immutable snapshot is available. Providers control their own sampling and reasoning settings. Report settings as run rather than claiming that a local seed makes provider outputs deterministic.

The publicized comparison requires three complete runs per question and method for pass³. Use the same answer label and claim-level rubric for all methods. Accuracy, unsafe affirmatives and wrong-year answers are separate outcomes. Refusals, timeouts and incomplete JSON stay in the denominator with the available safety evidence identified. The forecast below covers baseline QA calls only.

| Estimate assumption | Value |
| --- | ---: |
| Questions used for the budget ceiling | 400 |
| Modes per model | 2 |
| Providers | 2 |
| Repetitions per mode | 3 |
| Maximum planned calls | 4,800 |
| Budgeted input/output tokens per call | 1,280 / 384 |
| Conservative rates per million input/output tokens | $4 / $20 |
| Estimated total for both providers | $61.44 |
| Historical proposed ceiling including a buffer, declined | $80 |

The estimated cost multiplies the per-call input and output token allowances by list rates. Recalculate from the final frozen requests, count any billable reasoning inside the output allowance, and cap total calls and output tokens in the runner. Input token limits include schema and service overhead. A smaller approved cohort costs less. This forecast excludes any future course-equivalency LLM runs and follows the listed short-context rates for GPT-6.2 Sol and Claude Opus 5.5. [OpenAI API pricing](https://developers.openai.com/api/docs/pricing) · [Claude model documentation](https://platform.claude.com/docs/en/models/overview)

Use the zero-cost plan for hosted evaluation. Provider access requires the specified quota and billing checks. Freeze adjudication and verify outbound rights before any hosted run.

Run the offline request-shape and cost check with `python3 -B -m benchmarks.copilot.frontier`. It sends no requests and does not read API keys.
