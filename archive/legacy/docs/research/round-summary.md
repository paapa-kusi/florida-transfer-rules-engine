# Research round finding

In the exploratory replay after defense, zero-shot MiniLM ranked the matching Statewide Course Numbering System identity first on 108 of 141 IRSC-to-Hillsborough queries, compared with 97 for BM25. The gain was 7.8 percentage points, with a paired prefix-bootstrap 95% interval of +2.8 to +12.8. The query and candidates shared a subject prefix. In the preregistered run, the gain was 11.0 points on 146 queries. The hardened exclusions removed five clinic or zero-credit queries that MiniLM alone had ranked correctly. Both rankers' top-one outcomes held on the 141 retained queries. [Study](scns-descriptor-audit.md) · [Hardened replay](scns-descriptor-hardened-results.json)

## Résumé bullet

- Measured a 7.8-point top-1 gain for zero-shot MiniLM over BM25 in Florida course identity matching (76.6% vs. 68.8% on 141 queries across two held-out college catalogs) in a post-defense replay.

## README recommendation

Use this result as the research headline in the README's evaluation section after publication approval. Keep the scope in the headline or adjacent text. The benchmark covers two editions and ranks statewide course identity within subject-prefix candidate pools. The institution's credit determination remains a separate question.

## Other results

- **Selective policy prediction.** The frozen five-procedure router rejected all 37 held-out questions before reading the model answers. The conditional unsafe rate for that verifier is undefined at zero releases. Replaying an answer-only policy gave one unsafe release among 16 Qwen answers and two among 33 Llama answers. It also showed two Qwen unsafe claims hidden in clarification and abstention prose. [Study](selective-policy-prediction.md) · [Independent defense](selective-policy-prediction-defense.md)
- **Version staleness.** Page-level retrieval recovered the expected source first on all 13 dated pilot questions, while unscoped hybrid retrieved the exact clause first on 11. In the 13 additional constructed probes, the metadata guard withheld all eight Llama responses flagged by the study's corpus-relative rule. Three contradicted applicable policy. Five lacked date or edition support in the frozen corpus. Across all 26 questions, the combined retrieval and guard arm still passed three same-version polarity errors. [Study](version-staleness.md) · [Independent defense](version-staleness-defense.md)

The SCNS triage experiment found 12 model-adjudicated description divergences among 33 rank misses, compared with one among 33 sampled hits. A low-similarity cutoff found 13 divergences and missed one catalog-copy anomaly surfaced by ranking errors. The enrichment fell below the preregistered 25-point threshold when radiography was removed. Use the catalog anomaly as a source-review example. Treat the aggregate triage numbers as exploratory. [SCNS defense](scns-descriptor-audit-defense.md)

[Models, thread IDs and verdicts](receipts.md)
