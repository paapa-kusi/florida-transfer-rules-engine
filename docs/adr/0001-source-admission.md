# 0001. Admit catalog prerequisite citations for planner development

**Status** Accepted for the development fixture. Reviewed December 6, 2026.

## Context

The planner needs to trace multi-hop prerequisites, alternatives and minimum grades within one edition. The project has local public catalog captures and prior acquisition receipts. The source gate requires evidence of edition, publisher, exact locator, observation and appropriate reuse before admitting real material to an evaluation. [Source evidence gate](../../.omp/skills/source-evidence-gate/SKILL.md)

## Options considered

- Use an all-synthetic prerequisite graph. This gives complete control over test coverage and preserves existing fixture isolation. It leaves source interpretation untested.
- Extract complete catalog sections as an evaluation corpus. This would broaden coverage and simplify text lookup. The project has no verified corpus reuse grant and no revision history for those sections.
- Manually annotate a small set of cited prerequisite facts and pair them with synthetic coursework. This exercises real rule structure with precise citations. Unsupported branches remain visible and each annotation needs review against the original.

## Hypothesis

Source admission is an evaluation prerequisite. A later parsing-component trial must recover at least 5 percentage points more exact reviewed groups than its baseline before it can replace manual admission. That quality claim is untested. This record describes the requirement retrospectively. The completed pilot was exploratory.

## Decision

Use publisher-identified course prerequisite facts from two archived undergraduate catalog editions. The authority record joins the publisher, pinned PDF digest and one-based PDF page to a course entry under an exact institution and catalog year. Each record contains manually read course identifiers and grade floors, plus a brief factual paraphrase of any additional condition the planner cannot evaluate. The catalog facts support development checks with synthetic coursework. The PDFs and extracted wording remain local and ignored. The recorded reuse status is public citation only. A broader reuse or redistribution grant remains unverified. [Authority fixture](../../benchmarks/planner/authority.json) · [Catalog acquisition receipts](../copilot/catalog-receipts.json) · [Source inventory](../copilot/data-inventory.md)

| Publisher and edition | Pages used | Scope |
| --- | --- | --- |
| University of Florida, 2025–2026 undergraduate catalog | [1944](https://catalog.ufl.edu/pdf/2025-2026%20UF%20UGRD%20Catalog.pdf#page=1944), [2059–2060](https://catalog.ufl.edu/pdf/2025-2026%20UF%20UGRD%20Catalog.pdf#page=2059), [2372–2374](https://catalog.ufl.edu/pdf/2025-2026%20UF%20UGRD%20Catalog.pdf#page=2372) | 16 course entries covering selected accounting, chemistry and mathematics requirements. |
| Florida State University Office of the University Registrar, 2024–2025 Undergraduate General Bulletin | [240–241](https://registrar.fsu.edu/sites/default/files/documents/archive-bulletin-undergraduate/2024_gen_bulletin.pdf#page=240) | Five accounting course entries and the department's accounting-major enrollment conditions. |

The UF publisher's PDF URL and the document's 2025–2026 dates section identify the edition. Its running header and internal PDF title both display 2025–2025. The fixture pins the reviewed bytes and discloses the discrepancy so a reader can check the edition. UF's publication policy gives editions academic-year scope. The FSU bulletin cover names 2024–2025, and its publication statement identifies the Fall 2024 issue and annual schedule. The UTC observation in the fixture records local verification of the reviewed bytes. Exact online first availability and the histories of earlier revisions remain unknown. The evidence supports a selected catalog edition. An as-of timestamp or a student's applicable catalog requires additional evidence. [UF publication policy, p. 21](https://catalog.ufl.edu/pdf/2025-2026%20UF%20UGRD%20Catalog.pdf#page=21) · [UF edition context, p. 1921](https://catalog.ufl.edu/pdf/2025-2026%20UF%20UGRD%20Catalog.pdf#page=1921) · [FSU cover and publication statement, pp. 1–2](https://registrar.fsu.edu/sites/default/files/documents/archive-bulletin-undergraduate/2024_gen_bulletin.pdf#page=1)

## Consequences

### Representation and limits

- Every prerequisite group is required. Courses within a group are alternatives, and the group applies one grade floor to each alternative. A null floor means the cited prerequisite supplies a course requirement without a stated minimum grade. An empty group list is allowed only for a checked course entry. A missing course record leaves its prerequisites unknown.
- Grades and additional requirements stay attached to their own scope. UF MAP 4341 requires both MAP 2302 and MAP 4305 at C or better. MAP 4305 requires MAP 2302 and one of three linear algebra or engineering courses at C or better. MAP 2302 has three second-calculus alternatives. The cited sequence supports a multi-hop check and deduplication of MAP 2302. [UF mathematics, pp. 2373–2374](https://catalog.ufl.edu/pdf/2025-2026%20UF%20UGRD%20Catalog.pdf#page=2373)
- Scope limits capture conditions that coursework alone cannot establish. UF CHM 2211 requires CHM 2211L as a corequisite. UF ACG 3101 requires separate minimum scores on two assessments. FSU ACG 3101 accepts either a qualifying FSU ACG 2021 final score or a qualifying competency exam score. The FSU ACG 4201 entry requires ACG 3111 at C- or higher. The accounting-major section on the preceding page also sets course grades, competency evidence and an attempt limit for upper-level accounting enrollment. The planner retains those department conditions as scope limits for ACG 3101, ACG 3111 and ACG 4201, with page 240 attached to the ACG 4201 citation. The prerequisite groups represent the individual course entries. [UF accounting, p. 1944](https://catalog.ufl.edu/pdf/2025-2026%20UF%20UGRD%20Catalog.pdf#page=1944) · [UF chemistry, p. 2059](https://catalog.ufl.edu/pdf/2025-2026%20UF%20UGRD%20Catalog.pdf#page=2059) · [FSU accounting, pp. 240–241](https://registrar.fsu.edu/sites/default/files/documents/archive-bulletin-undergraduate/2024_gen_bulletin.pdf#page=240)

Use exact institution, edition and course identifiers. Similar course numbers across institutions or editions establish no mapping. An unresolved qualifier, missing record on a required branch, or conflicting authority requires abstention where there is no fully supported alternative. The development result concerns prerequisite order under the cited rules. Transfer-credit awards, credit duplication, major admission, registration clearance, and course availability require their own authorities. The reviewed sites' public access rules and copyright notices are documented in the source inventory. [Access and reuse receipts](../copilot/data-inventory.md#archived-catalog-parse)

### Review amendment

An independent reading checked the course entries against the archived PDFs. It found that the initial FSU ACG 4201 annotation had carried the department's ACG 3101 grade floor as a direct prerequisite group while omitting other conditions from the same department section. The corrected annotation preserves the course-entry prerequisite in the group and records all applicable department qualifications as scope limits. This includes the separate rules on accounting competency for transfer coursework and enrollment after repeated attempts. [FSU accounting, pp. 240–241](https://registrar.fsu.edu/sites/default/files/documents/archive-bulletin-undergraduate/2024_gen_bulletin.pdf#page=240)

### Recheck the evidence

Compare both local artifacts with the recorded digests. A PDF reader can open the cited page indexes directly. PDFKit on macOS extracted the reviewed clauses from the exact local files, including the cross-page FSU accounting rule. For a new source, check a supported chain, a missing requirement and a conflicting or out-of-edition case against the original before extending planner coverage.

```sh
shasum -a 256 build/copilot/raw-catalogs/UF-2025-2026.pdf \
  build/copilot/raw-catalogs/FSU-2024-2025.pdf
python3 -m json.tool benchmarks/planner/authority.json >/dev/null
```
