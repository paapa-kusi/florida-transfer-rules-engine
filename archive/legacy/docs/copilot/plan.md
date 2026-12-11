# Transfer Copilot plan

Transfer Copilot will help Florida transfer students distinguish published credit equivalency, how credit applies to a degree, and what remains unresolved for their intended term. The public showcase continues to demonstrate the existing verifier while the new data and model are evaluated.

| Milestone | Evidence required for release |
| --- | --- |
| Public source foundation | Reproducible artifact lineage, permitted reuse, explicitly published decision types, inventory of joined descriptions and unjoined rows |
| Course matching | Institution, catalog-year, and course-family leakage audit, frozen test digest, paired results on the same real queries for each available baseline |
| Grounded policy QA | Catalog-year resolution, exact scope retrieval, verified citations, deterministic decision authority, bounded tools, abstention when evidence is incomplete |
| Independent evaluation | Independently labeled public questions, agreement before reconciliation, fixed metrics and denominators, sealed predictions and paired uncertainty |
| Product release | Traceable demo results, accessibility checks, measured findings, model card, and hosted regression coverage |

## Decisions

- Course matching ranks candidates from titles, descriptions and credits. Source and target identifiers are join keys and must be removed from model inputs where they encode the answer. Report any identifier-based SCNS baseline by itself.
- A published prerequisite mapping can establish applicability to the named program under its own conditions. It cannot establish unrestricted credit or major admission. An unlisted course is unlabeled. Use explicit non-equivalence decisions for binary evaluation.
- A catalog year is part of the question and evidence scope. Use exact matches or ask for clarification. Publication, observation, and the catalog's effective interval have separate meanings.
- Retrieval and language models propose evidence or structured questions. Only an authenticated, applicable verifier result can produce a decision. The renderer uses the verifier's controlling citations and does not publish model-written policy claims.
- Public access, processing rights, and redistribution rights are tracked separately. Unknown reuse status keeps original bytes and verbatim passages out of Git. Public questions are paraphrased, with question-level provenance and no personal details.
- Keep generated regression fixtures separate from real evaluation, and retain the original failures and denominators. Record model digests and inference settings. Do not compare models on different query sets without reporting the difference.
- Use free local models first. Hosted comparisons follow the [zero-cost compute plan](zero-cost-compute.md) and require an approved outbound packet. Holdout results, pilot outcomes and estimated inference costs are reported separately.

The proposed repository name is `transfer-copilot`. The current repository remains the release target pending owner approval for a rename.

## Local typed entry point

Run `python3 -B -m copilot.ask PATH_TO_TYPED_FACT.json` to try the narrow policy flow with the pinned local Qwen2.5 7B model and an existing Ollama service. The command uses the typed file's institution scope, subject, term kind and requested term. It offers observed clauses for that subject to the model. The verifier decides the typed question first, and the renderer releases its decision only when the offered evidence covers every controlling clause and the proposal selects one. Unsupported cases abstain without freeform policy text.

The local Qwen2.5 7B engineering smoke used a clearly fictional UF CLAS fact with the Physics II lab missing. It returned the scoped `NOT_MET` decision with two controlling citations. The interface accepts structured facts only. Natural-language interpretation and finding a student's catalog-year entitlement are outside that check.
