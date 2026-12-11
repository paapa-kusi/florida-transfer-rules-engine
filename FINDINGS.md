# Findings

1. The public snapshot contains 2,419 distinct published positive mappings and 1,362 distinct explicit USF no-equivalent decisions. Four Santa Fe physics matches use the statewide numbering rule. UCF coverage is limited to Valencia. [Source inventory](data/transfer/README.md)
2. A source can establish a course match and leave the credit award open. FSCJ and UF list ACG 2021 for three and four catalog hours respectively. UF Warrington lists the match. The audit shows the one-hour difference and links to both catalogs and the mapping. [UF source and catalogs](data/transfer/README.md)
3. Broward's accounting pair requires both source courses. ACG 2011 in progress keeps the bundle partial even when ACG 2001 is complete. [Packaged-engine check](tests/audit-engine.test.cjs)
4. The first source-backed replay passed 71 of 79 covered scenarios. All eight misses came from an omitted USF nursing capture. Admitting the full nursing response through the same normalization rules brought covered disposition to 79/79. The unchanged deck also recorded 26/26 correct term withholdings and 0/105 wrong-version affirmatives. [Frozen deck](data/transfer/student-audit-questions.json) · [Scorer](scripts/check_transfer_audits.cjs)
5. A publisher may date an observation without assigning the mapping to a term. The UF and UCF mapping pages leave terms unstated. USF publishes validity dates for some rows. The auditor keeps these scopes distinct. [Source inventory](data/transfer/README.md)

Prior experiments remain in the [pre-audit revision](https://github.com/paapa-kusi/florida-transfer-rules-engine/blob/a8550d8a876d2fca634a512bf983c73ba06dbe06/FINDINGS.md).
