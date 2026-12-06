# Overnight transfer pathway outcome

## Release attempt

The reviewed and executed integration was `b528794ee3a53a21158f30347b90dfa9556d1069`, with evaluator pin `fe116ab5a6ec6f2ae598764c22018405b037d18c`. The one authorized local run on December 6, 2026 exited **2 in 0.27 s**. Preflight verified the executable and engine pins and the non-gold input digests. During prediction input validation, the frozen coursework state `IN_PROGRESS` raised `ValueError` in `_DevelopmentCourseState`. The adapter accepts `COMPLETED`, `NOT_COMPLETED`, and `UNKNOWN`. Native `CourseStatus` also supports `IN_PROGRESS`. [Adapter](../../dev_adapter.py) · [Native evaluator](../../typed_policy.py)

The **96-case cohort remains sealed, with zero cases scored**. The wrapper recorded a failed attempt before prediction sealing or gold access. There is no custody receipt, released output directory, score, paired comparison, confidence interval, or safety bound. The error is a release-blocking schema incompatibility. It supplies no observation about policy correctness, coverage or safety. The aggregate worker handoff and failed-attempt sidecar remain in the local receipt directory `/private/tmp/transfer-holdout-release-ape6c1jo`.

| Failure category | Interpretation |
| --- | --- |
| Input schema or adapter failure | The observed error stopped the run before scoring. |
| Unsupported scope, reasoned abstention, unresolved authority or cast error | Distinct outcomes in the scoring design. Unsupported or unassessed opportunities supply no evidence of safety. A failed cast can still retain an independently preserved native safety signal. |
| Assessed decision or safety error | Wrong status, missing or extra controlling clauses, unsafe affirmatives, and wrong-version affirmatives require a scored comparison on the preregistered cohorts. All remain unmeasured for this release. |

[Scoring design and limitations](../../DESIGN.md) · [Preregistered gates and intervals](PLAN.md)

## Reproduced local evidence

- The defensive review summary records two clean independent reviews of the exact candidate. The archived handoff records 327 tests passing on Python 3.11.0 and 3.13.5, compatibility matches for 238 captured CLI invocations and 2,016 synthetic typed outputs, and nine pinned historical outputs reproduced twice. Closeout independently reran the 327-test suite on Python 3.13.5, the historical replays, the nine-pin check, export freshness and both Node 23.6.1 smokes. The replay verified all 53 protected paths. Historical results remain tied to the archived engines and fixtures. [Blue review handoff](blue-review-handoff.md) · [Historical pins and digests](../historical/index.json) · [Historical replay handoff](../historical/HANDOFF.md)
- The offline UX audit records 102 Chromium and axe checks across 17 states, three widths and two themes. It recorded zero horizontal overflow and zero axe violations, and verified larger touch targets, visible keyboard focus, full selector labels and dated evidence. The audit includes before/after captures and V8 source-range counts. Screen-reader output, native select-popup keyboard selection and Lighthouse remain unverified. [UX audit and capture index](../../docs/ux-audit/README.md)
- Local CI evidence consists of the individual checks, packaging receipts and workflow definitions. On the exact candidate, `python3 -B .github/ci/coverage.py` traced 3,131 of 3,580 inventoried executable Python lines while running all 327 tests. The trace covers in-process lines. Subprocess and branch coverage are outside its scope. Actions semantic lint, full local Actions execution, hosted CI and deployment remain unverified. [CI handoff](../../.github/ci/HANDOFF.md)

## Matched size and performance

Measured at the archived base `e1bd7bcdcebb1aefa00976331f3867d2f99f4b87` and the exact reviewed `b528794`. File and logical byte counts come from Git blobs. LOC below counts physical LF lines. The inventory's product category includes CI scripts and explorer test and audit scripts. Its archive scope excludes the overnight fixture lane.

| Inventory measure | Archived base | Reviewed candidate |
| --- | ---: | ---: |
| Files in scope | 93 | 209 |
| Product files | 14 | 29 |
| Product LOC | 2,769 | 6,233 |
| Product executable lines, Python / JavaScript | 1,883 / 327 | 3,835 / 1,164 |
| Product bytes | 150,043 | 325,886 |
| Policy files / bytes | 8 / 29,949 | 8 / 29,949 |
| Product plus policy bytes | 179,992 | 355,835 |
| Test files / LOC / bytes in the test category | 11 / 2,628 / 156,535 | 18 / 5,203 / 313,308 |
| Python unit tests passed, CPython 3.13.5 | 206 | 327 |

The timing receipt used CPython 3.11.0 on one x86-64 Mac, the same 11 development facts, and 40 trials per revision per mode. Warm and explicit-registry batches used 1,100 calls per trial. The RSS receipt used Darwin `time -l` on 24 fresh processes per revision for the same Florida audit command. CLI stdout matched byte for byte.

| Measured workload | Archived base p50 / p95 | Reviewed candidate p50 / p95 |
| --- | ---: | ---: |
| Fresh Florida audit CLI wall time, ms | 78.54 / 84.51 | 78.75 / 85.84 |
| Cold worker wall time, ms | 74.16 / 80.61 | 76.84 / 82.32 |
| Cold import, ms | 36.82 / 39.68 | 38.69 / 41.99 |
| First call after facts load, ms | 0.407 / 0.527 | 1.148 / 1.470 |
| Second cold-worker call, ms | 0.090 / 0.112 | 0.113 / 0.174 |
| Warm default registry, μs/call | 76.62 / 84.52 | 88.66 / 96.29 |
| Explicit registry, μs/call | 31.98 / 33.10 | 41.60 / 47.77 |
| Fresh CLI peak RSS, median bytes | 15,364,096 | 15,255,552 |

The local benchmark worktree `t3-b8440dfe-d3cc64187cdbbf82` retains `build/overnight-matched/b528794.json`, `b528794-rss.json`, and `b528794-inventory.json`, including raw samples and the per-file inventory. The 100× performance goal and 50% product LOC reduction are unmet. Product size rose by 3,464 lines and 175,843 bytes against the archived base. The one-engine goal is also unmet because independent legacy decision paths remain active. The implementation and measured comparisons are deterministic. No ML inference ran. [Plan](PLAN.md) · [Rulings](RULINGS.md)

## Defensive review

These fixes were exercised with fictional inputs and local snapshots. Repair references are ancestors of the reviewed integration. The findings were transcribed from `build/overnight-matched/defensive-review.md` in the benchmark worktree and checked against the Git history and [blue review handoff](blue-review-handoff.md).

| Severity | Reproduced defect | Repair at the reviewed integration |
| --- | --- | --- |
| High | Wording observed after cutoff supported an earlier positive. | Require authenticated cutoff wording and keep the diagnostic in the receipt. `6a0975c` |
| High | A past award month masked a conflicting future award term. | Reject conflicting years and withhold the same-year route without a term calendar. `6a0975c`, `c075a2c` |
| Medium | A later course-list control or blank controlling source ID could pass. | Require both applicable controls and a source ID for controlling evidence. `6a0975c`, `ae0618a` |
| Medium | Deep or non-finite JSON, duplicate courses and invalid term text escaped validation. | Bound JSON loading, reject duplicate courses before sorting, and validate years and ASCII seasons. `6a0975c`, `df2837e`, `fe116ab` |
| High | A revised rescission or missing competing capture disappeared from authority selection. | Keep applicable unresolved controls in the cutoff gate without admitting them as evidence. `df2837e`, `a7964bc`, `eae3e54` |
| High | Unsupported placeholders counted toward assessed safety, and conflicts masked missing required controls. | Exclude unsupported opportunities from assessed safety and preflight each required role. `e5dc37d`, `ae0618a` |
| Medium | Inapplicable rules caused false conflicts and verified retained wording could be ignored. | Filter definite exclusions and bind archived wording to the exact reviewed clause and digest. `a7964bc`, `313cd36`, `ae0618a` |
| High | A rescission masked missing checklist authority or unknown modality. An incomplete checklist could bypass rescission. | Establish checklist and scope authority before deciding whether rescission applies. `bd6d6e8`, `f3adb37`, `9f5e6b5` |
| High | Unproven or incompatible term bounds could authorize citations, hide a competitor, or earn conflict credit. | Compare concrete matching term kinds and withhold credit when a relevant competitor lacks scope proof. `bd6d6e8`, `f3adb37`, `9f5e6b5`, `fe116ab` |
| High | Isolated Python imported an unverified parser before bootstrap and failed after consuming the attempt. | Bootstrap using the wrapper and standard library, then load pinned project code. `272c34f` |
| Medium | Legacy execution raised after the shared evidence gate had already failed. | Gate both arms before running legacy, and preserve native safety for affirmatives that did execute. `c2ca4a2` |
| Low | Reusing a bridge output directory raised a traceback. | Return exit 2 and preserve existing contents. `ae0618a` |

## Remaining gates

Promotion and publication remain blocked. Exact authority depends on retained reviewed captures, including unavailable UF CLAS and retrospective UCF response bytes. The bridge lacks an audited native version ID. Local fixture, browser and replay evidence cannot close the preregistered holdout gates.

For a future separately authorized evaluation, first compare the release schema's vocabularies against the exact pinned adapter and scorer. Exercise every declared enum member, including `IN_PROGRESS`, using fictional schema fixtures and report validation outcomes only. Keep this preflight outside prediction, gold access and the one-shot marker path. Review and pin any compatibility change before authorizing a new evaluation. Preserve the failed receipt without retrying the consumed release. This documentation commit changes no code, runtime source pins or frozen evidence.
