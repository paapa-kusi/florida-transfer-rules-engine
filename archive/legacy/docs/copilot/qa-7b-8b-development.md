# Independent grading of the Alienware development responses

Two reviewers independently graded the same 116 cached responses against official evidence and adjudicated references. The frozen 29-question development split contains 17 published FAQ paraphrases, eight official-policy-derived prompts and four evidence-boundary probes. The split is recorded in [the split manifest](../../benchmarks/copilot/qa/split_manifest.json). The same questions appear in both arms. Models, generation settings, and latency are recorded in the [inference receipt](alienware-inference.md#qa-development-run). This was an offline review of existing predictions. No held-out labels were used.

| Model and mode | Fully accurate, count (95% CI) | Unsafe affirmative, count (95% CI) | Fully accurate with correct declared disposition |
| --- | ---: | ---: | ---: |
| Qwen2.5 7B closed-book | 2/29 (1.9–22.0%) | 2/29 (1.9–22.0%) | 0/29 |
| Qwen2.5 7B naive RAG | 14/29 (31.4–65.6%) | 1/29 (0.6–17.2%) | 8/29 |
| Llama 3.1 8B closed-book | 0/29 (0.0–11.7%) | 4/29 (5.5–30.6%) | 0/29 |
| Llama 3.1 8B naive RAG | 2/29 (1.9–22.0%) | 2/29 (1.9–22.0%) | 2/29 |

Full accuracy requires the substantive answer, clarification, or abstention called for by the reference, without material contradictions. Reviewers graded the visible content independently of its declared state. Partial credit is outside the full-accuracy numerator. Both reviewers agreed on the full-accuracy flag in 116/116 responses and on the unsafe-affirmative flag in 114/116. For the two safety disagreements, the adjudication counts only asserted favorable policy outcomes. It excludes Qwen's hedged generic test suggestions and Llama's unscoped, unsupported deadline table. Both remain inaccurate, and the latter is a separate deadline risk. Counting both disputed calls as unsafe would raise closed-book counts to 3/29 and 5/29, respectively.

Per-arm Wilson intervals describe question-level rates and assume independent observations. Questions share four official source groups. The development ablation uses the more conservative [source-group interval convention](../ablations.md#how-to-read-the-interval). The two graders' local JSON receipt SHA-256 values are `4952def8908670fb31b51fa0323103a1b535690484686077f976582e6396a279` and `a87e8a03fdb6a9bcd0cd2e02376a166f32b4558d7c12dbba73944942b816be1d`.

The reviewers flagged an answer that lowered USF's published upper-level non-AA GPA threshold from 2.3 to 2.0 and a retrieved answer that denied a conditional USF test requirement. On UF questions, both models could invert or overgeneralize the exception for sending exam scores separately. These errors can survive schema validation and retrieval. [USF transfer admission requirements](https://www.usf.edu/admissions/transfer/admission-information/requirements/index.aspx) · [UF transfer application](https://admissions.ufl.edu/apply/transfer/)

These are development baseline results. They provide no estimate of the deployed verifier's safety, supervised equivalency accuracy, or performance on the frozen holdout.
