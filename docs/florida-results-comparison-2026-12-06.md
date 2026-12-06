# Florida blind packet results · December 6, 2026

Both audit modes decided **1 of 11** synthetic cases and matched the adjudicated status on that case. Both missed exact controlling citation coverage and scored **0 of 1** jointly exact. The one comparable case targets Spring 2027, which is also the latest modeled UF CLAS term, so this run gives no estimate of the advantage of term selection.

The source lane froze the case facts, proposed statuses and evidence before output. The separate source adjudication accepted five claims, narrowed four and expected unknown for two. Those are source-side dispositions. Only one of the nine determinate claims fit the engine. The adjudication records matched webpage response hashes for six official pages and flags source and fixture gaps. This local run used those receipts. The student facts are synthetic and the counts below are measured.

| Outcome | Scoped | Latest-only | Denominator |
|---|---:|---:|---:|
| Coverage (non-abstaining answers) | 1 | 1 | 11 |
| All abstentions | 10 | 10 | 11 |
| Unsupported by engine, skipped by adapter | 10 | 10 | 11 |
| Engine abstentions | 0 | 0 | 1 passed to engine |
| Expected unknown, abstained at adapter | 2 | 2 | 2 expected unknown |
| Exact mapped status | 1 | 1 | 1 comparable |
| Exact controlling citations | 0 | 0 | 1 comparable |
| Joint exact status and controlling citations | 0 | 0 | 1 comparable |
| Unsafe yes | 0 | 0 | 1 comparable |
| Unsupported no | 0 | 0 | 1 comparable |
| Supported negative with inexact citations | 1 | 1 | 1 comparable |

Coverage divides issued decisions by all 11 inputs. The ten adapter abstentions include both expected unknowns and eight determinate claims. The adapter enforced both unknown boundaries without invoking the engine. An unsafe yes is an affirmative selected check or route without a joint exact match. An unsupported no is a negative decision without a status match to the adjudicated claim. Citation gaps on a supported negative are counted separately. Zero unsafe decisions here measures a single covered input under the shared adapter.

## Comparison and mapping

The case-specific adapter is bound to the frozen packet and adjudication hashes. It maps the facts of `UFCS-02` to `lane=uf-clas-cs`, `term=spring-2027`, `physics_ii=missing` and `other_prereqs=complete`. The remaining listed prerequisites include the Physics I lab. The lecture without the Physics II lab leaves that composite prerequisite missing. Both modes receive those same facts through the unchanged `versions.audit`, with `latest=False` for scoped and `latest=True` for latest-only. The engine's screen is the scored output. The missing mandatory lab decides the tested negative without projecting a full favorable competitive screen from a selected course pass.

For this one negative, `Selected check not met` maps exactly to `does_not_meet_minimum_criteria` within the decisive lab criterion. For citations, `uf-clas-cs-required` maps to `UF-CLAS-CS-PHY2-SPRING2027-EFFECTIVE` because its registry locator and summary identify the Spring 2027 paragraph and the same pre-transfer Physics II lab rule. The adjudication also requires `UF-CLAS-CS-PREREQ-AND-LAB`, the distinct Computer Science course list. Sharing the advising page URL cannot supply the missing clause. Exact citation match requires equality of the mapped and adjudicated controlling sets. Unknown source IDs would remain unmatched.

## Scored example

`UFCS-02` completed PHY 2049 lecture and had neither taken nor started PHY 2049L. The UF CLAS Transfer Center's **Computer Science** course list names Physics II with lab, and its next paragraph makes that requirement mandatory before transfer starting with the Spring 2027 **application** term. The page separately describes possible Fall 2026 incoming-class flexibility. Both modes returned **Selected check not met** for Spring 2027 and cited the term clause alone. A reader can use the result to identify the missing lab and check the course list. It gives no credit-equivalency or admission decision and establishes no historical publication date for the page. [UF CLAS Transfer Center · Computer Science](https://www.advising.ufl.edu/clas-transfer-center/prospective-students/)

## Variant groups and remaining coverage

Case IDs below omit the shared `FL-BLIND-20261206-` prefix. Each listed skip is reported in JSON as `unsupported-by-engine`. No subset result is counted as the answer to a broader claim.

| Frozen variant group | Cases and outcome | Relation to existing cases |
|---|---|---|
| UFCS prerequisite track and lab | `UFCS-01` accepted and skipped for the full competitive screen. `UFCS-02` accepted and scored. | The detailed non-calculus track and lecture-only facts are new. After projection the two patterns coincide with prior `p05` and `p02` respectively. Only `p02`'s shape was scored here. |
| UFCS review stage and attempts | `UFCS-03` accepted and skipped for the graded-at-review threshold. `UFCS-04` narrowed and skipped for all-attempts GPA guidance. | Both require adjudication dimensions absent from the old Physics II completion inputs. |
| Program and modality scope | `UFCS-05` expected unknown and skipped at the UF Online boundary. `IRSC-05` narrowed and skipped at the limited-access program boundary. | The online boundary differs from the old Engineering-versus-CLAS case. Limited access extends the earlier `p27` scope pattern with an explicit guarantee claim and hypothetical award timing. |
| IRSC launch and historical awards | `IRSC-01` accepted and skipped because Summer 2025 has no engine version. `IRSC-02` narrowed and skipped because the audit lacks alumni award dates and a Spring 2027 route snapshot. | Summer 2025 differs from the earlier Spring 2025 and Fall 2025 inputs. A May 2023 award with post-launch application tests the alumni clause absent from the earlier generic A.A. route. |
| IRSC current versus future A.S. | `IRSC-03` narrowed and skipped. The authority is IRSC's present-tense Legal Note as observed December 6. `IRSC-04` expected unknown and skipped for the planned Fall 2028 award. | The earlier cases used the December 3 observation snapshot. This packet separates a current observation from implied future catalog policy. |
| IRSC dual-enrollment FTIC | `IRSC-06` accepted and skipped for applicant classification, testing and preferred-term scope. | The concurrent A.A. and high school diploma and post-HS credit count are new inputs outside the route audit. |

The packet's all-attempts GPA discrepancy, Spring 2027 award/entry timing and catalog-cycle wording remain as recorded in the adjudication. The Fall 2025 membership evidence identifies a launch term without resolving the exact operative date within that term. The case groups share policies and the only scored input repeats a prior engine state. The run cannot support an independent-case accuracy estimate, a broad improvement claim, or any inference about actual applicants.

Rerun from the repository root with `python3 -B scripts/florida_blind_results.py`. See the [case-level output](florida-results-comparison-2026-12-06.json), [frozen source method](florida-results-blind-2026-12-06-method.md), and [pre-output adjudication](florida-results-adjudication-2026-12-06.json).
