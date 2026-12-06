# ADR 0004 · Keep extracted prerequisite links behind source review

## Context

Catalog PDF layout and prerequisite wording vary by edition. A list of course codes can locate likely links and still lose the distinction between alternatives, required courses and grade floors.

## Options considered

- Annotate the publisher's entries and verify them against the original PDF.
- Extract candidate edges with course-code patterns within each prerequisite clause.
- Add a limited grammar for groups and grade floors. Leave undecodable clauses in a review queue.

## Decision

Keep manually reviewed entries as the graph authority. Freeze and measure the limited extraction candidate as a development diagnostic. The extractor does not admit any course to the runtime graph.

## Consequences

On eight selected PDF pages, adding group parsing to lexical extraction recovered 48/49 reviewed edges versus 45/49 from lexical extraction alone. All proposed edges within the 21 reviewed entries agreed with the references. Exact groups and grade floors matched 12/21 course entries. Comparison of only codes cannot detect every consequential error. [Extraction report](../copilot/catalog-extraction.md)
