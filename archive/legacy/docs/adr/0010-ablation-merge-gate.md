# ADR 0010 · Require evidence before retaining a component

## Context

The catalog experiments measured development examples from two editions. Related questions reuse the same course entries. Case-level intervals and higher ranking scores can make a small pilot look more conclusive than it is.

## Options considered

- Keep a component whenever a development metric improves.
- Allow an experimental implementation to remain callable behind a flag.
- Require a predeclared benefit on paired frozen evaluation inputs, and retain only the evidence and Git revisions for cut implementations.

## Hypothesis

Checking the paired evidence before merge will reduce unsupported optional component retentions from the pilot's proposed graph rollout to zero. The decision rule for new components requires a prespecified practical gain, a 95% paired interval excluding zero in the favorable direction, and a latency or cost result within the ADR's stated budget.

## Decision

Write the hypothesis, comparison, inference settings, resource budget, metric and acceptance threshold in a committed ADR before implementation. Compare the same frozen, independently labeled questions with each component enabled and disabled. Pin seeds and budget for stochastic runs. Use the relevant independent sampling unit for uncertainty and document unverified assumptions. Compare one change at a time. If the interval includes zero, the practical gain misses the threshold, or the resource budget is exceeded or unverified, cut the optional implementation from the active tree. Keep its evidence and findings. A development-only pilot does not qualify a component for promotion.

Use the same method for a leave-one-out study after the system is assembled. Freeze and document the complete system first. Keep the full-system baseline fixed across removals. Report cases a removal makes unsupported in the fixed denominator.

## Consequences

The catalog experiment predates this gate. Retrospective hypotheses are labeled as such and cannot qualify it for promotion. The frozen inputs, prediction records and code revisions remain available for review. The existing verifier's authority boundaries stay in force. Compare any change to those boundaries in an offline experiment before it can affect answers. The independent reviewer checks the evidence row before reviewing implementation. The documentation check validates the published rows against the pinned catalog receipts. It does not establish a component's value by itself.
