# Design

## User job and decision boundaries

A transfer applicant or policy reviewer needs to know which published clause governs a specific question and what evidence would resolve it. The explorer uses hypothetical coursework to make the distinction visible. A statewide A.A. pathway, a named institution route, a selected prerequisite checklist, and a limited-access program review are distinct decisions. A documented route or completed checklist leaves admission undetermined.

The target term and its role select the policy scope. An application term and an entry term can differ. The evaluation date and evidence cutoff bound what could be known, using the earlier date when both are supplied. A board vote, a launch announcement, a credential award, the first observed copy of a page, and the rule's effective term carry different meanings. The registry can admit a later-observed snapshot when publication anchors it before or at the cutoff and no recorded modification after the cutoff blocks it. A verified pre-cutoff artifact can also clear the modification check. When a later-observed snapshot is used, the output flags it separately for controlling and context clauses. The flag cannot establish the exact earlier wording. That requires independently verified evidence of the wording and its date. See the [Florida source evidence](reports/Florida%20transfer%20policy%20evidence.md) and [cutoff tests](tests/test_typed_cutoff_checklist.py).

## Architecture and authority

The typed path uses structured facts and a curated [authority registry](policy/florida-typed-clauses.json). The evaluator checks the question, scope, modality, term and visible evidence before applying rules. Decided outputs identify the controlling clause IDs and keep supporting background as context. Missing scope, unresolved versions, incomplete alternatives, or unavailable controlling evidence lead to a reasoned no-answer. An unsupported question or input has its own outcome. A definitive negative requires an applicable rule and facts sufficient to rule out the relevant alternatives. [Typed evaluator](typed_policy.py)

The capture-bound [adapter](dev_adapter.py) checks source contact metadata, exact response bytes and independently reviewed clause spans. Review binds the capture and the typed clause identity. A requirements checklist also needs the same full checklist fingerprint on both the course-list and application-term controls. A URL, a matching page title, or a digest supplied without matching bytes cannot confer authority. Registry coverage is finite and deliberately visible.

Typed policy and the four legacy decision paths use one [rule kernel](evidence.py) for ordered condition matching and three-valued requirements. Each entry point supplies scope-specific facts and rule rows, then renders its established status and citations. The typed path retains its cached registry and exact capture gates. The earlier Florida snapshots and fictional fixtures retain distinct authority and timing. For example, the legacy December 3 CLAS snapshot cannot be substituted for the December 6 observation in the typed registry. Moving those sources into one authority registry requires matching captures and explicit scope and date roles.

Both browser views use [shared renderers](showcase/shared.js) over the same [exported CLI cases](showcase/export.py). Their layout and evidence wording remain specific to each view.

## Scoring and custody

[Scoring primitives](score_typed.py) compare outcome, polarity, status, abstention reason and citation sets. [Earlier report projections](typed_scoring.py) reuse those comparisons and retain their original denominators and field names. Historical replay uses its original pinned sources.

The [prediction bridge](prediction_bridge.py) runs the pinned evaluator and adapter bytes and emits a facts hash, shared registry binding and native receipts. The comparison requires the same reviewed clause identities for both sides. Labels enter through the separate [scorer](score_typed.py). It aligns case IDs and fingerprints, keeps eligible denominators fixed, and scores exact status and controlling clause sets. Coverage, reasoned abstentions, unsupported inputs and cast errors are distinct. The scorer can retain native polarity and an audited version signal after a citation cast error. The pinned bridge emits a null selected version because neither pinned evaluator returns an audited selected version ID. An affirmative with a null version fails an applicable temporal safety check. An unavailable native signal leaves that opportunity unassessed, and an empty denominator yields an undefined rate.

Freeze case families and expected outputs before tuning, keep source-derived labels with the independent labeler or coordinator, and record what each role could see. Hashes attest to identity. The custody record establishes when labels and predictions were available. Cases that share a template or project down to the same engine state can contaminate a split even if their facts differ. Once a held-out case informs a fix, it becomes a revealed regression. The [historical replay](scripts/replay_historical.py) checks old receipts against pinned Git objects. A future blind estimate requires a new family-disjoint freeze. [Evaluation protocol](archive/overnight/PLAN.md)

## Alternatives and regression evidence

| Alternative or observed defect | Decision and regression |
| --- | --- |
| Latest-only version selection can issue a positive decision for the wrong term. | Use explicit term and version scope. The original frozen inputs reproduce the difference against latest-only selection. [Evaluation report](docs/florida-evaluation-report.md) |
| Unfielded search can surface an institution-route clause for a limited-access program question. | Use search as a baseline and gate decisions on registered authority. The retrieval boundary fixtures check exact applicable clause sets and required abstentions. [Retrieval tests](tests/test_retrieval.py) |
| The older constructor rejected observations after the evaluation date. The observation date can be useful for sensitivity runs. | Represent the observation and apply publication, modification and cutoff rules before using it as evidence. Tests cover earlier, equal and later evidence and keep observation-only sensitivity separate. [Cutoff tests](tests/test_typed_cutoff_checklist.py) |
| The older checklist cited the Physics II term clause for a negative that Calculus alone decided. | Cite the sufficient course-list control and move the term clause to context. Preserve the original mismatch in the frozen score and test the narrower citation across combinations of course statuses. [Frozen checklist report](docs/florida-checklist-fresh-outcome-2026-12-06.md) · [Typed evaluator tests](tests/test_typed_policy.py) |
| A citation cast error could obscure a native affirmative. | Preserve the native safety signal and test that cast errors remain visible to scope and temporal gates. [Bridge tests](tests/test_prediction_bridge.py) · [Scorer tests](tests/test_score_typed.py) |

A generative retrieval pipeline was outside the implemented evidence path. The product uses deterministic rules and clause-level provenance. Its results describe that system.
