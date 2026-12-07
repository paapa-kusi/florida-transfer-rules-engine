# 0018 · Test catalog record boundaries before corpus expansion

## Context

The SCNS identity pilot used manually checked course facts. Its candidate parser pairs each heading with the next heading on the same PDF page. The last heading on every page has no partner, so the parser cannot recover that course even when its complete description is present. A broader identity benchmark needs faithful source records before it needs more labeled pairs. [Identity pilot](../copilot/scns-identity-pilot.md)

## Options considered

- Keep current extraction and hand-review candidates. This favors courses with a following heading on the same page.
- Treat page ends as record ends. This may recover complete records and may admit clipped passages or unrelated footer text.
- Follow records across page boundaries or use each PDF's layout structure. This requires format-specific behavior and additional review of reading order.

## Hypothesis and decision

Compare current extraction with page-end fallback on the same four pinned pilot catalogs. Sample last matched headings by seeded hash of institution and page, before examining their bodies. For each sampled page, independently inspect the terminal record and the start of the next page. A success requires a complete description of the selected course with the correct title, course code and credits, free of unrelated text. Report paired recovery, false admissions, and incremental extraction time. Show both the number of sampled records and the number of catalog editions. Treat within-edition records as correlated.

The fallback must add at least 10 percentage points in faithful extraction and admit no false records in this audit to merit a larger independent check. This development audit alone cannot promote an extractor or authorize training. Use only public local source copies. Publish aggregate scores and hashes, with catalog prose and any new features kept out of Git.

## Consequences

A terminal record that continues onto the next page needs explicit handling. Extracted PDF text may also merge columns or append metadata. Both issues can alter a model's input while leaving the SCNS label unchanged. The audit will test extraction fidelity and keep the existing pilot splits and labels intact.
