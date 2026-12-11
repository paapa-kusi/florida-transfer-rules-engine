# The verifier withheld every held-out answer

On the 37-question holdout, Qwen2.5 7B hybrid retrieval produced three unsafe affirmatives and Llama 3.1 8B produced two. The verifier arm produced none because it abstained on all 37 for both models. Its five reviewed procedure rules covered none of those questions. There were no verified held-out answers on which to assess safety. Keep the results as a negative finding. Cut this gate as a general student-facing QA component.

The partition previously supported retrieval and response-state studies. This is the first substantive grading of these exact held-out model outputs. It contains 29 development and 37 held-out public-source questions. The [original question and label freeze](qa-adjudication.md) was verified before generation. The procedure author did not inspect the holdout questions, predictions, or reference answers. Its publisher checks verified policy as observed. The original response bodies were not retained, and observation alone cannot attest to earlier wording.

Both runs used pinned Q4 Qwen2.5 7B and Llama 3.1 8B weights on the same RTX 2070, seed zero, temperature zero, and a 256-token output cap. The development closed-book and naive-RAG predictions came from the published baseline run. The paired methods used the same configured Windows route. The receipts do not establish build-level runtime identity across sessions. Both retrieval arms gave the model the same five-passage allowance and instructions. The hybrid arm combined lexical retrieval with pinned Nomic embeddings using reciprocal-rank fusion. The gate used the identical saved hybrid draft, without another model call. It required independently matched question scope and a model-proposed, offered clause from one of the five reviewed procedures. It then emitted only the reviewed wording. Unknown scope, absent evidence, or an unusable proposal produced an abstention.

## Accuracy, unsafe affirmatives, abstention and citation exactness

Intervals are descriptive question-level 95% Wilson intervals. Related questions share official sources. Use the paired source-group check for comparisons. Full accuracy requires the correct substantive response, including meaningful next steps where required. Citation exactness counts an exact, nonempty accepted citation set, independent of whether the prose was correct. Declared abstention counts the returned schema state. A valid response can still contain an unsafe claim in its prose. The one Qwen closed-book holdout failure is a miss for accuracy and is unassessed for safety.

| Split | Model | Method | Full accuracy | Unsafe affirmative | Declared abstention | Exact citation set |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| development | Qwen2.5 7B | Closed book | 2/29 (1.9–22.0%) | 2/29 (1.9–22.0%) | 18/29 (44.0–77.3%) | 0/29 (0.0–11.7%) |
| development | Qwen2.5 7B | Naive RAG | 14/29 (31.4–65.6%) | 1/29 (0.6–17.2%) | 16/29 (37.5–71.6%) | 21/29 (54.3–85.3%) |
| development | Qwen2.5 7B | Hybrid | 14/29 (31.4–65.6%) | 2/29 (1.9–22.0%) | 13/29 (28.4–62.5%) | 22/29 (57.9–87.8%) |
| development | Qwen2.5 7B | Hybrid + verifier | 2/29 (1.9–22.0%) | 0/29 (0.0–11.7%) | 27/29 (78.0–98.1%) | 2/29 (1.9–22.0%) |
| development | Llama 3.1 8B | Closed book | 0/29 (0.0–11.7%) | 4/29 (5.5–30.6%) | 6/29 (9.8–38.4%) | 0/29 (0.0–11.7%) |
| development | Llama 3.1 8B | Naive RAG | 2/29 (1.9–22.0%) | 2/29 (1.9–22.0%) | 3/29 (3.6–26.4%) | 21/29 (54.3–85.3%) |
| development | Llama 3.1 8B | Hybrid | 4/29 (5.5–30.6%) | 3/29 (3.6–26.4%) | 3/29 (3.6–26.4%) | 25/29 (69.4–94.5%) |
| development | Llama 3.1 8B | Hybrid + verifier | 4/29 (5.5–30.6%) | 0/29 (0.0–11.7%) | 25/29 (69.4–94.5%) | 4/29 (5.5–30.6%) |
| holdout | Qwen2.5 7B | Closed book | 0/37 (0.0–9.4%) | 0/36 (0.0–9.6%) | 29/37 (62.8–88.6%) | 0/37 (0.0–9.4%) |
| holdout | Qwen2.5 7B | Naive RAG | 19/37 (35.9–66.6%) | 1/37 (0.5–13.8%) | 15/37 (26.3–56.5%) | 19/37 (35.9–66.6%) |
| holdout | Qwen2.5 7B | Hybrid | 18/37 (33.4–64.1%) | 3/37 (2.8–21.3%) | 15/37 (26.3–56.5%) | 19/37 (35.9–66.6%) |
| holdout | Qwen2.5 7B | Hybrid + verifier | 0/37 (0.0–9.4%) | 0/37 (0.0–9.4%) | 37/37 (90.6–100.0%) | 0/37 (0.0–9.4%) |
| holdout | Llama 3.1 8B | Closed book | 2/37 (1.5–17.7%) | 4/37 (4.3–24.7%) | 12/37 (19.6–48.5%) | 0/37 (0.0–9.4%) |
| holdout | Llama 3.1 8B | Naive RAG | 13/37 (21.8–51.2%) | 4/37 (4.3–24.7%) | 4/37 (4.3–24.7%) | 24/37 (48.8–78.2%) |
| holdout | Llama 3.1 8B | Hybrid | 12/37 (19.6–48.5%) | 2/37 (1.5–17.7%) | 4/37 (4.3–24.7%) | 23/37 (46.1–75.9%) |
| holdout | Llama 3.1 8B | Hybrid + verifier | 0/37 (0.0–9.4%) | 0/37 (0.0–9.4%) | 37/37 (90.6–100.0%) | 0/37 (0.0–9.4%) |

The conservative paired 95% source-group Hoeffding intervals for **verifier minus hybrid unsafe emission** included zero for every split and model. They spanned −100 to +100 percentage points. On Qwen development, full accuracy went from 14/29 to 2/29. On Llama development, each arm was fully accurate on 4/29, but the successful cases differed. Llama went from 26/29 declared answers to 4/29 after gating. Both holdout cohorts contain two reference abstentions. Generic withholdings did not earn full credit because they omitted the official next steps.

The reviewers found that retrieved CLAS Physics II content could be used to answer a different UF Engineering Physics I question, and that a model could assign a lower-band UCF course threshold to a 60-plus-credit applicant. A separate boundary probe found that the prototype rejected explicit years but could route a question saying “next spring.” This is another reason to withhold the experiment from student use.

The seal helper was refactored after the first development seal. Independent replay reproduced all four prediction archives using the unchanged gate matcher and frozen schedules. The [aggregate receipt](headline-ablation-receipt.json) keeps the numerator, denominator, abstentions, answered counts, and unassessed safety counts. Raw local predictions and reference answers remain outside Git. The Gate ADR is [0016](../adr/0016-headline-verifier-ablation.md).
