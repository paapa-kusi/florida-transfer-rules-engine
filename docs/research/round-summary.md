# Research round finding

Zero-shot MiniLM ranked the matching Statewide Course Numbering System identity first on 113 of 146 IRSC-to-Hillsborough queries, compared with 97 for BM25. The 11.0 percentage-point gain had a paired prefix-bootstrap 95% interval of +4.7 to +17.6 points across 54 prefixes. The search candidates shared the query's subject prefix. Independent replay reproduced the original ranks, and a follow-up that masked hyphenated course codes and institution names reproduced both hit totals. The study measures course identity retrieval from two official catalog editions, with statewide identity assigned from their published codes. [Study](scns-descriptor-audit.md) · [Independent defense](scns-descriptor-audit-defense.md)

After correcting the extraction, masking and tie-handling issues flagged in defense, MiniLM ranked the match first on 108 of 141 queries, compared with 97 for BM25. The gain was 7.8 points (paired 95% interval +2.8 to +12.8). Use the hardened replay for the headline. [Hardened replay](scns-descriptor-hardened-results.json)

## Résumé bullet

- Improved top-1 matching of Florida statewide course identities by 7.8 percentage points over BM25 (76.6% vs. 68.8%, 141 catalog queries) using zero-shot MiniLM on two held-out college catalogs.

## README recommendation

Use this result as the research headline in the README's evaluation section after publication approval. Keep the scope in the headline or adjacent text. The benchmark covers two editions and ranks statewide course identity within subject-prefix candidate pools. The institution's credit determination remains a separate question.

## Other results

- **Selective policy prediction.** The frozen five-procedure router rejected all 37 held-out questions before reading the model answers. The conditional unsafe rate for that verifier is undefined at zero releases. Replaying an answer-only policy gave one unsafe release among 16 Qwen answers and two among 33 Llama answers. It also showed two Qwen unsafe claims hidden in clarification and abstention prose. [Study](selective-policy-prediction.md) · [Independent defense](selective-policy-prediction-defense.md)
- **Version staleness.** Page-level retrieval recovered the expected source first on all 13 dated pilot questions, while unscoped hybrid retrieved the exact clause first on 11. In the 13 additional constructed probes, the metadata guard withheld all eight Llama responses flagged by the study's corpus-relative rule. Three contradicted applicable policy. Five lacked date or edition support in the frozen corpus. Across all 26 questions, the combined retrieval and guard arm still passed three same-version polarity errors. [Study](version-staleness.md) · [Independent defense](version-staleness-defense.md)

The SCNS triage experiment found 12 model-adjudicated description divergences among 33 rank misses, compared with one among 33 sampled hits. A low-similarity cutoff found 13 divergences and missed one catalog-copy anomaly surfaced by ranking errors. The enrichment fell below the preregistered 25-point threshold when radiography was removed. Use the catalog anomaly as a source-review example. Treat the aggregate triage numbers as exploratory. [SCNS defense](scns-descriptor-audit-defense.md)

[Models, thread IDs and verdicts](receipts.md)
