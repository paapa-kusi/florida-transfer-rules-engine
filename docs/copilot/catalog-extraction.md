# PDF prerequisite extraction diagnostic

The candidate reads eight text pages from two pinned local publisher PDFs using macOS PDFKit. It identifies course headings, isolates labeled prerequisite sections, and proposes course codes, alternatives and grade floors with their page locators. The parser never reads the benchmark labels. It was written by a reader already familiar with the selected entries, so the comparison is a development diagnostic.

| Measure on 21 independently reviewed course entries | Result |
| --- | ---: |
| Course ID and page located | 21/21 |
| Exact prerequisite groups and grade floors | 12/21 |
| Correct lexical edge proposals | 45/45 |
| Reference edges recovered with lexical code matches | 45/49 |
| Correct edges combining lexical and structured proposals | 48/48 |
| Reference edges recovered with structured proposals added | 48/49 |

Of the 21 reviewed entries, 12 parsed, eight were unsupported, and one lacked a labeled prerequisite clause. Another 53 apparent entries on these pages are unscored. Three wrapped FSU links were recovered by the group grammar. The candidate still missed ACG 3101 → ACG 2021, left mixed conjunctions and standing or examination conditions unresolved, and flagged the UF organic chemistry corequisite without interpreting it. It took 2.93 s locally including source hash checks and PDFKit startup. No machine-extracted requirement was promoted into the reviewed graph. [Source acceptance and reuse](../adr/0001-source-admission.md) · [Decision](../adr/0004-catalog-extraction.md)

Run against the pinned PDFs already staged in the ignored local archive. The parser prints structured candidates only. Keep source bytes, candidate files and the PDFs under `build/`.

```sh
mkdir -p build/copilot/extraction
python3 -B -m benchmarks.planner.extraction.candidate > build/copilot/extraction/candidates.json
python3 -B -m benchmarks.planner.extraction.score build/copilot/extraction/candidates.json
```

The FSU registrar also lists ACG 4201 in its final Fall 2024 and Spring 2025 schedules. That supports historical planning questions under the FSU 2024–2025 catalog. Future offerings, seats, and a student's schedule remain unknown. [Fall 2024, p. 4](https://registrar.fsu.edu/sites/default/files/documents/archive-class-search/2024-9Undergraduate.pdf#page=4) · [Spring 2025, p. 5](https://registrar.fsu.edu/sites/default/files/documents/archive-class-search/2025-1Undergraduate.pdf#page=5)
