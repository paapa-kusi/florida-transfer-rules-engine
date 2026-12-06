# Evidence admission and scoring milestone

The [upgrade brief](upgrade-brief.md) records the research and sizing method. This milestone reduces complexity in three of the highest-ranked functions and hardens two input boundaries. UF Economics and the typed UF CLAS checklist now share one evaluator for required components and alternative groups. Separate legacy decisions and scoring formats remain in use.

## Complexity and size

| Function | Radon CC before | Radon CC after |
| --- | ---: | ---: |
| `dev_adapter._case` | 43 | 10 |
| `dev_adapter._validate_contact` | 34 | 8 |
| `score_typed._project` | 36 | 6 |
| `typed_policy.FactRecord.__post_init__` | 11 | 9 |
| `typed_policy._Run.controls` | 25 | 23 |
| `typed_policy._checklist` | 22 | 18 |
| `typed_policy._credential` | 11 | 9 |
| `florida.audit` | 15 | 13 |

All newly extracted functions have CC ≤10. The same 23 product files total 5,635 physical lines and 296,080 bytes at `fa16d88`, and 5,695 lines and 298,141 bytes at `8fd09a1`. The input and score refactors initially added 67 lines. The course evaluator consolidation then removed seven lines and 289 bytes within the same scope. The product size reduction and repository-wide CC targets remain open.

The UX evidence branch retains 69 lossless screenshots at `7a6a8d5`. The main tree removes 24,107,324 bytes of screenshot blobs and retains the hero and audit receipts. Git history retains the original images.

## Verification

- The adapter comparison matched serialized results and errors on 162 fictional inputs. The scoring comparison matched 62,208 fictional row projections and both rendered formats of a 45-row paired report with 10,000 bootstrap draws.
- The coursework regression traverses the capture-bound adapter with `IN_PROGRESS` and checks `ABSTAIN`, `INSUFFICIENT_EVIDENCE`, and no controlling citations. Construction rejects malformed required fact dates. A real later observation continues to be recorded with an earlier cutoff.
- The existing public regressions continue to check that a decisive Calculus shortfall cites the course list alone. The Physics II term rule stays in context. The earlier implementation had already corrected that over-citation and accepted later observations.
- The shared course evaluator matched 4,509 serialized regression outputs. The candidate passed 329 Python tests and the showcase export check. The replay runner verified 53 protected paths and reproduced nine historical outputs twice.

The [new synthetic benchmark](../../benchmarks/synthetic/README.md) quantifies native registry behavior at the reviewed pin and leaves adapter custody checks in the Python regression suite.

## Matched latency

| Workload | `0f3b83c` p50 / p95 | `8fd09a1` p50 / p95 |
| --- | ---: | ---: |
| Warm default registry, 1,100 calls | 108.16 / 125.07 ms | 107.80 / 120.91 ms |
| Explicit registry, 1,100 calls | 49.85 / 57.82 ms | 47.81 / 57.69 ms |
| Full development comparison command | 110.44 / 122.29 ms | 114.39 / 139.18 ms |

Local CPython 3.11.0, 21 alternating pairs, nearest-rank p95. The warm measurements cover whole batches. The comparison command includes process startup and report generation. These runs establish local workload timings. [Raw samples](timing-first-milestone.json)
