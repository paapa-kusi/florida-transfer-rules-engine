# Rule and scorer consolidation

The typed, snapshot, versioned, breadth and historical decision paths use a common [rule kernel](../../evidence.py). Rule tables express ordered conditions and three-valued requirements. The typed evaluator retains its cached clause registry and verifies applicable scope, effective term and capture authority. Earlier snapshots still supply their original source records. They differ in observation date and policy scope, so complete registry consolidation depends on reviewed corresponding source captures. [Design](../../DESIGN.md)

One scoring implementation compares decision and citation outcomes. Legacy report projections preserve their field names and denominators. The static showcase and explorer use shared presentation functions for the same frozen data.

## Complexity and code size

| Function | Tool | a20b9aa | 3ff6643 |
| --- | --- | ---: | ---: |
| Prediction bridge build | Radon | 39 | 9 |
| Bridge review mapping | Radon | 34 | 7 |
| Independent review | Radon | 35 | 9 |
| Paired scoring | Radon | 31 | 8 |
| Adapter claim admission | Radon | 28 | 9 |
| Typed checklist | Radon | 18 | 9 |

Radon measured a maximum Python function or method CC of 10. Lizard found zero violations of CC 10 across the three shipped JavaScript scripts. Both scans used the paths in the [measurement receipt](consolidation-measurement.json). Class aggregate complexity is outside the function cap.

| Revision | Physical product lines | Product bytes |
| --- | ---: | ---: |
| Earlier engineering baseline fa16d88 | 5,635 | 296,080 |
| Previous milestone a20b9aa | 5,695 | 298,141 |
| Consolidated candidate 3ff6643 | 5,682 | 286,959 |

Product code fell by 13 physical lines and 11,182 bytes from the preceding milestone. It remains 47 lines above the earlier engineering baseline. Both counts include handwritten browser assets. The new shared script is counted and the superseded schema probe was removed from the current tree. Its original bytes remain available at the historical Git pin. Generated data and tools for replay, evaluation, and CI are outside the product count, using the [original inventory definitions](upgrade-brief.md).

## Verification

- Matched 17,496 synthetic typed JSON outputs against the preceding milestone. Both exact-cutoff and compatibility outputs were checked. The CLI export preserved the committed data bytes.
- Reproduced native and normalized predictions for all 48 development and 72 held-out cases, with the same fixed denominators and safety findings. The original scores were retained. [Prediction parity receipt](../../benchmarks/synthetic/parity-3ff6643.json)
- Passed all 329 Python tests and both Node smoke tests. Reproduced nine historical outputs twice and verified 53 protected paths. [Historical replay](../../scripts/replay_historical.py)
