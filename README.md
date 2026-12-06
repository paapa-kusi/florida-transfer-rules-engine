# Transfer Pathway Auditor

Rules-based policy QA for college transfer, with decisions tied to the institution, application term, and controlling evidence.

![Transfer case explorer showing a hypothetical Santa Fe to UF Engineering Computer Science case with unknown Physics I lab evidence](docs/ux-audit/hero.png)

## Quickstart

From a local Git checkout with history and Python 3, run these commands on macOS.

```sh
open showcase/explorer/index.html
python3 -B evaluation.py
python3 -B scripts/replay_historical.py
```

The [case explorer](showcase/explorer/index.html) opens locally. Select the UF CLAS Computer Science term comparison to see the same hypothetical coursework reach transition review in fall and miss a required prerequisite in spring. Open the evidence to see which rule governs each term. The demo evaluates selected policy checks and leaves admission undetermined.

## Measured results

| Fixed synthetic population | Observed result | Reproduction |
| --- | --- | --- |
| Original Florida regression review, 25 evaluated of 30 frozen inputs | 0/25 wrong-version affirmatives with term scoping, 6/25 with latest-only selection. This counts positive decisions issued under the wrong version. | The evaluation command reports `independent_review.metrics`. [Evaluation report](docs/florida-evaluation-report.md) |
| Older typed holdout, 8 frozen cases | The pinned evaluator decided 0/8. Three cases failed before evaluation, and decided-case exactness is undefined. | Historical replay verifies the [holdout score](docs/florida-typed-holdout-score-2026-12-06.json). |
| Older checklist and cutoff packet, 7 frozen cases | The checklist candidate decided 2/7 and matched status and exact controlling clauses on 1/2 decisions. The older interface decided 0/7 and could not express most of these questions. | Historical replay verifies the [checklist score](docs/florida-checklist-fresh-score-2026-12-06.json). |

[Design and scope](DESIGN.md) · [Findings](FINDINGS.md) · [Maintainer handoff](HANDOFF.md)
