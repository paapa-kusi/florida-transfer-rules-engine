# 0017 · Evaluate course identity from publisher catalog facts

## Context

Florida's SCNS matches prefix, last three digits and the applicable lab suffix across participating institutions. A different designation can supply a distinct-identity comparator within the same subject. This says nothing about a registrar's credit decision, elective acceptance, or degree application. [Florida Statutes § 1007.24](https://www.flsenate.gov/Laws/Statutes/2026/1007.24) · [UF catalog and exceptions](https://catalog.ufl.edu/UGRD/courses/)

## Options considered

- Train against missing institution-table entries or treat a different number as a credit denial.
- Use raw catalog descriptions without source-specific processing review.
- Use independently verified factual descriptions of the published courses and the narrower statewide identity outcome.

## Hypothesis and decision

The frozen exploratory pilot contains 16 earlier-edition training pairs and 18 later-edition holdout pairs. Institution, edition and subject prefixes are disjoint. Training and prediction use only short factual titles, topic summaries and credits. The GPU never receives held-out labels or raw publisher text. Do not tune from the nine held-out source choices or inspect their labels until predictions seal.

Compare BM25, the pinned Apache-2.0 MiniLM encoder, the same encoder with a rank-4 LoRA adapter, and the pinned MiniLM cross-encoder reranking the two candidates. Use seed 19, fp16 on the existing RTX 2070, four training steps, learning rate 0.0002, and source-prefix paired intervals. Measure choice accuracy, opaque-ID prediction alignment and batch timing. Require a five percentage point gain, a paired 95% interval excluding zero and a safety-relevant independent transfer evaluation before promotion. Exact SCNS identity by construction is a label check rather than an independent baseline of predictive skill.

## Consequences

Human-authored factual features were written with identities visible, and the cohort is too small to establish learned generalization. Institutional denials require a separately aligned out-of-distribution freeze. This pilot cannot confer credit, estimate unsafe course promises, or authorize serving model decisions.
