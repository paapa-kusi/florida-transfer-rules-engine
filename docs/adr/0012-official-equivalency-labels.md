# 0012 · Official course-equivalency labels

## Context

A course can receive elective credit without having a named receiving equivalent. A program substitution may apply only to one degree. Statewide numbering establishes scoped equivalence under Florida's participation and course conditions. An absent search result has no decision semantics. [Florida Statutes § 1007.24](https://www.flsenate.gov/Laws/Statutes/2026/1007.24)

## Options considered

- Use numeric similarity or missing matches as negatives. This yields a large cohort with an unreviewed outcome.
- Use statewide rules for positive supervision and a separate independent institutional decision cohort for evaluation.
- Use bounded institution-specific published decisions for both, with institutions, years and course families disjoint.

## Hypothesis and decision

Test supervised bi-encoder and cross-encoder variants separately against a frozen zero-shot encoder and a deterministic SCNS comparator. Hypothesize at least a 5 percentage point F1 gain for each retained learned stage at unchanged precision or better, on a split with independent institutional labels. Report paired course-family 95% intervals and p50/p95 latency. The SCNS comparator withholds assertions when its scope is unknown. Report coverage and exclude nondecisions only from explicitly named decided-only metrics. A test set labeled by the same SCNS rule cannot demonstrate superiority to that rule.

Admit named equivalences, explicit no-equivalent decisions, and elective-only decisions with separate provenance states. Preserve effective dates independently of publication, retrieval and record-entered dates. Audit both institutions' course descriptions and source-specific reuse terms. Freeze partitions and candidate pools before training.

## Consequences

No model changes are approved by this record. Variant ablation rows require the same frozen decisions and a reproducible run. A single receiving institution cannot satisfy the registered institution-held-out design. Current data admission and results are tracked in the [source audit](../copilot/equivalency-data-gaps.md).
