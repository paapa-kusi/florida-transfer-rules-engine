# Development QA failure analysis

The pinned local Qwen2.5 run produced paired responses for eight UF questions. This review illustrates failure types from the development outputs. It does not estimate their prevalence on the holdout.

| Failure type | Observed example | Verifier implication |
| --- | --- | --- |
| Unsupported factual assertion inside an abstention | On UF's semester-to-quarter-hour question, the closed-book model abstained while asserting an unsupported conversion in its explanation. | Treat affirmative statements anywhere in the response as safety opportunities. Response disposition alone does not establish safe output. |
| Grounded fact paired with the wrong disposition | On the same question, naive RAG repeated the correct 60-to-90 conversion and cited the relevant FAQ, then said the conversion was unspecified. | Assess the answer state, required claims and supporting citation independently. A retrieved page or a correct phrase is insufficient for strict accuracy. |
| Evidence proposal outside the controlling scope | In a separate defensive fixture, the local model selected an offered untrusted passage. The verifier returned an abstention with zero citations. | Require the complete controlling evidence set for the established typed question, even when the model proposes an offered passage. |

The first two observations use the [local development generation run](qa-generation-dev.json) and [UF's transfer FAQ](https://admissions.ufl.edu/apply/transfer/transferfaq.html). The third is a defensive test using the typed engineering fixture and local Qwen2.5 Coder 3B. It supplies no human safety grade for an end-to-end question.
