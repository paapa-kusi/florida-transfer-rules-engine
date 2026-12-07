# Catalog record boundary ablation

The terminal-record fallback recovered three faithful course descriptions and admitted one incorrect description in 24 sampled PDF pages. The false admission copied a neighboring graduate course into an undergraduate record. The fallback failed the preregistered acceptance rule and stays out of the extractor. [Protocol](../adr/0018-scns-extraction-boundaries.md)

| Component | Metric | Without | With | Δ with 95% CI | n | Eval set | Cost and latency impact | Verdict |
| --- | --- | ---: | ---: | --- | ---: | --- | --- | --- |
| Treat page end as a record boundary | Faithful terminal records recovered | 0/24 | 3/24 | +12.5 pp [0, +80.4] | 24 | Four dated Florida catalogs, terminal headings only | $0 marginal. Median 1.35–6.25 ms added per catalog for the text pass | Cut |

The four-edition Hoeffding interval assumes independent edition-level observations and clips to the possible range because this fallback leaves the existing arm untouched. The four editions form a convenience sample. The descriptive row-level Wilson interval for 3/24 is 4.3–31.0%. The sample targets the current parser's known omission and gives no estimate of overall catalog recall.

| Edition | Pages with matched headings | Fallback heuristic candidates on all pages | Audited fallback admissions | Faithful admissions | False admissions | Added p50 / p95 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| FSU 2023–24 | 188 | 0 | 0/6 | 0/6 | 0 | 5.60 / 7.14 ms |
| FIU 2023–24 | 287 | 33 | 1/6 | 0/6 | 1 | 5.45 / 6.56 ms |
| College of Central Florida 2024–25 | 81 | 13 | 2/6 | 2/6 | 0 | 1.35 / 1.46 ms |
| UF 2024–25 | 578 | 61 | 1/6 | 1/6 | 0 | 6.25 / 7.90 ms |

The full-page counts are heuristic outputs before deduplication or review. Timing covers only suffix extraction and screening on cached page text. It excludes PDF decoding, source checks and human review. The run used PyMuPDF 1.27.2.3 and 20 local repetitions per edition, with nearest-rank p95.

## Audit trace

Use the exact editions and PDF digests in the [identity pilot](scns-identity-pilot.md). For each edition, enumerate the pages where the original heading pattern matched, and keep its last match. Select the six pages with the lowest SHA-256 of `terminal-audit-v1:<institution code>:<one-based PDF page>`. The original parser omitted all selected headings because it needed a following match on the same page. The fallback took each suffix through page end, kept the same metadata cutoffs and validity checks, and sent zero new rows to training. An independent reviewer checked admitted rows and inspected continuation on the next PDF page.

| Code | Sampled PDF pages | Audited outcome |
| --- | --- | --- |
| FSU | 293, 381, 402, 456, 522, 525 | No new admissions |
| FIU | 129, 354, 379, 425, 443, 636 | Page 354 falsely admitted. The next heading starts with a graduate course number outside the undergraduate pattern, so its text was folded into the candidate. |
| CCF | 240, 242, 248, 274, 276, 278 | Pages 276 and 278 faithfully recovered. Two descriptions continue onto another page and stayed rejected. |
| UF | 1893, 2003, 2263, 2302, 2335, 2412 | Page 2003 faithfully recovered |

The catalog PDFs and scripts are local inspection artifacts. Exact replay requires those local inputs. The SHA-256 values are `f42241ece1c72e3d92e700e0ef2392b6773a58a1ba38240904b86398f990a34d` for the original parser, `fcbd4089e3e07629ccfdfd3924df97d48f508364f78c11b37e66bfd309d7ecb5` for the comparison script, and `e85178be766f9afcbef72207b58642c4f1a58593783721057218b15cf4574ea0` for the inspection receipt.

Use any recognized next course heading as a hard boundary before applying filters for the target course level. For continuation across pages, confirm reading order and course ownership against the source layout. A future extractor should be checked on fresh catalog editions before its output can enter an independent benchmark. [Candidate editions and agreement sources](equivalency-expansion-sources.md)
