# ADR 0002 — Evaluate catalog traversal against archived prerequisite evidence

## Context

A graph can return more links by traversing farther. A useful benchmark needs independent source references, an explicit edition boundary, and a way to count unsupported edges.

## Options considered

- Score cases generated from the graph. This is cheap to replay and shares transcription errors with the graph.
- Score independently read course-entry links. This tests the graph against the archived source.
- Score live applicant plans. This requires verified transcript, transfer, availability and program evidence outside the current pilot.

## Hypothesis

Independent evaluation must detect a known deliberately wrong edition in every run of the frozen boundary probe. This is a verification invariant. Actual agent trajectory gains remain unmeasured. This record describes the requirement retrospectively. The completed pilot was exploratory.

## Decision

Measure whether the Pathway Planner follows same-edition prerequisite references beyond the first lookup. Use a fixed development cohort of eight positive archive-based course questions and one edition-boundary question. Compare recursive traversal with a one-hop lookup and a retrieval-limited traversal over the same admitted evidence. Report the edition-boundary result separately.

The questions are authored probes of real, published enrollment requirements. They contain no applicant facts and were not sourced from student records or a publisher FAQ. This cohort measures retrieval and traversal of catalog prerequisite evidence. It cannot establish eligibility, course availability, transfer credit, admission, population-level accuracy, or advisor agreement.

## Gold and custody

The labeler read original archived PDFs with PDFKit and transcribed the course dependencies before reading planner code, curated authority rows or scored output. The graph implementer and catalog curator worked in parallel. The parties agreed on course coverage before the initial seal. The questions were developed for this pilot and have been scored during development.

| Revision | Questions SHA-256 | Source-policy decision |
| --- | --- | --- |
| 1 | `46e247e927b9a1913da4734b0762d1c24aa15e8e5c93a7d2efe5de5c5e79ae14` | Initial scored development run. One FSU accounting department rule supplied an additional edge from ACG 4201 to ACG 3101. |
| 2 | `28e7045d099e3226c2e3aa2286c3c6d8d154fed101f438c01028fbe431059564` | Fresh source review found other departmental grade, competency and attempt requirements in the same passage. The amended scope grades course-entry edges and documents department rules as contextual qualifications. It also removes a stray FSU annotation from the UF ACG 3101 row. |

Every question in the [current revision](../../benchmarks/planner/questions.jsonl) records the publisher PDF URL and archived byte digest, together with the department, section and 1-based PDF page for each admitted course entry it reaches. The FSU 2024–2025 case has a supplemental locator for the departmental context. The local archive [receipt](../copilot/catalog-receipts.json) records the copies observed on December 6, 2026. The editions supply the catalog scope. That observation date describes the local copy, and the receipt provides no first-publication timestamp or redistribution grant. Keep the raw PDFs and extracted prose local. The benchmark stores original question wording, factual course identifiers and locators.

| Publisher and edition | Locators | Coverage |
| --- | --- | --- |
| [University of Florida, 2025–2026 Undergraduate Catalog](https://catalog.ufl.edu/pdf/2025-2026%20UF%20UGRD%20Catalog.pdf) | Accounting Courses p. 1944, Chemistry Courses pp. 2059–2060, Mathematics Courses pp. 2372–2374 | Seven probes spanning accounting, organic and inorganic chemistry, and calculus and differential equations |
| [Florida State University, 2024–2025 Undergraduate Bulletin](https://registrar.fsu.edu/sites/default/files/documents/archive-bulletin-undergraduate/2024_gen_bulletin.pdf) | Accounting Major Area Requirements and Undergraduate Courses p. 240, Undergraduate Courses p. 241 | ACG 4201 with course-entry edges and departmental context |
| [Florida State University, 2023–2024 Undergraduate Bulletin](https://registrar.fsu.edu/sites/default/files/documents/archive-bulletin-undergraduate/2023_gen_bulletin.pdf) | Accounting Undergraduate Courses p. 239 | ACG 4201 edition-boundary probe. The archived source exists and the fixed planner subset leaves this edition out. |

Use canonical codes with a space and any letter suffix. The target and edition identify one course in one institution. A course edge runs from a course to one of the prerequisites named in its course entry. Compare the *union* of edges across explicit choices. Store the alternative groups separately because a union cannot distinguish one-of from all-of. The prerequisite of a prerequisite is an edge in the closure even if its destination also appears directly under the target. A repeated edge counts once.

Each accepted path ID represents a maximal root-to-leaf chain of known edges. It has the format `INSTITUTION/EDITION: TARGET > COURSE > COURSE`. A leaf can be an admitted row without further named course prerequisites or a missing frontier row. The latter remains unknown. A path ID identifies one chain of evidence. A chain alone cannot satisfy a policy with joint requirements. Keep grade, examination, standing, program and experience conditions associated with their source entries. Corequisite and credit-limit examples in the cohort contribute no prerequisite edges.

## Evaluation

Run all three configurations using the same institution, catalog edition, target and catalog records. The one-hop baseline reads the target's admitted requirements and stops. The retrieval-limited baseline expands over the target and up to five BM25 hits indexed by course and prerequisite codes. The full graph follows every admitted course prerequisite in the same edition. Both graph configurations report missing course rows as an unknown frontier.

- For the eight positive questions, score each exact edge-set match and report micro edge precision and recall. Preserve per-question predictions so one larger graph cannot conceal misses elsewhere.
- Report scope abstention separately for the probe of the unadmitted FSU edition. A passing result must withhold the graph for the requested scope.
- Attach descriptive 95% Wilson intervals to the case rates. Questions share course rows and source families. The intervals describe this comparison and do not support generalization to other programs.
- Use the pinned questions and authority digests to reproduce the score. The checked report scores edges and abstention. Path IDs, evidence locators, alternative groups and unknown frontiers are available for separate semantic audits. Those measures and synthetic graph regressions are outside the reported catalog score.

The evaluation's expected operation graph has four stages. Resolve exact institution and edition before looking up a course. Inspect the target's catalog evidence before recursive expansion. Expansion may depend on the outputs of preceding inspections, with independent branches free to run in any order. Emit evidence after the stages required for the result have finished. An unavailable scope goes directly from scope resolution to abstention. These are conceptual dependencies. Claims about observed tool trajectories require recorded events with operation IDs, dependencies and evidence IDs, and a separate check of those records.

## Consequences

The cohort is small, partly overlapping, and scoped to known archive rows. Shared source families and repeated prerequisite branches make per-question results correlated. The benchmark supplies a reproducible comparison within its chosen catalog subset. Report unmeasured path, evidence, and qualification checks explicitly. A future expansion should register new archive sections or publisher-authored questions and obtain independent labels before a scored run.
