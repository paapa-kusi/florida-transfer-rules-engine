# SCNS course-identity pilot

The audited dataset has 40 distinct course records from four official Florida catalogs. FSU and FIU 2023–24 supplied 16 training pairs. College of Central Florida and UF 2024–25 supplied 18 held-out pairs across six subject prefixes. Institution, edition and subject prefixes were disjoint. Descriptions are original factual summaries of official catalog entries, written with course identities visible. The GPU received only masked features, training labels and opaque row IDs. Course codes, institutions, and catalog years were excluded from model text. Holdout labels stayed on the Mac until predictions sealed.

Same statewide identity uses the prefix, last three digits, and applicable lab suffix. The first digit denotes level. A different within-prefix identity supplies a contrasting course for this task. That label carries no finding about an institution's credit decision. The statutory transfer guarantee has additional participation, completion and exception conditions. [Florida Statutes § 1007.24](https://www.flsenate.gov/Laws/Statutes/2026/1007.24) · [UF course numbering](https://catalog.ufl.edu/UGRD/courses/)

| Institution and edition | Official PDF SHA-256 |
| --- | --- |
| [FSU 2023-2024](https://registrar.fsu.edu/sites/default/files/documents/archive-bulletin-undergraduate/2023_gen_bulletin.pdf) | `eada7082bbd477c2f25d0723cd965c06bbd33f75c702f005edbc0be9be02912e` |
| [FIU 2023-2024](https://digitalscholarship.fiu.edu/nanna/record/2189/files/2023___2024_UGRD_PDF.pdf?registerDownload=1&version=1&withMetadata=0&withWatermark=0) | `d5acb8fac74f5d3672c100525947382becbc91ecdd4d3ea5ccb9d1cae59836e3` |
| [CCF 2024-2025](https://pr.cf.edu/files/college-catalog/CF-2024-2025-College-Catalog.pdf) | `98972ea81292fc0f165748f94aa1637a7ef0183470ed995a6129293fbe7c3a91` |
| [UF 2024-2025](https://catalog.ufl.edu/pdf/2024-2025%20UF%20Undergraduate%20Catalog.pdf) | `a9fd1267c0b17e2eed3b8e9cd4e5d34d36ab2227e02bb57dab21bb5325fa9a52` |

## RTX 2070 measurement

Each held-out query was ranked against one matching course and one different-identity course in the same subject. This is nine two-candidate choices. It does not evaluate catalog-scale retrieval, an open-set rejection classifier, or confidence for issuing student advice.

| Method | Correct top choice | 95% Wilson interval |
| --- | ---: | ---: |
| BM25 | 8/9 | 56.5–98.0% |
| Zero-shot MiniLM | 9/9 | 70.1–100.0% |
| MiniLM plus LoRA | 9/9 | 70.1–100.0% |
| LoRA shortlist plus cross-encoder | 9/9 | 70.1–100.0% |

The paired 95% prefix-group intervals span −100 to +100 percentage points. LoRA and cross-encoding added zero top-choice hits. The experiment cut both components. The zero-shot lead over BM25 also does not establish a reliable improvement. LoRA updated weights in four fp16 steps, with 0.560 seconds for the fit section and 227,441,664 peak allocated GPU bytes for the measured process. GPU inference was a single 20-pair batch including two out-of-distribution probes. Initial zero-shot scoring took 0.587 s, warmed LoRA scoring 0.013 s, and cross-encoding 0.042 s. The cold and warm numbers cannot establish a paired latency gain. The first attempt stopped before an optimizer step when the environment sought an uncached optional kernel. The completed run used the existing standard CUDA kernels offline.

On the two USF scope probes, all three neural methods assigned a higher score to CCF ACG2021 paired with its listed USF ACG2021 match than to CCF ACG2450 paired with the same target. The publisher records an explicit no-equivalent decision for the latter. Both probes share a target, and this subject appears in training. The diagnostic tests receiver and authority shift only. It has no threshold or coverage estimate. FIU substitution denials were excluded from this observation because their scopes or matched dated descriptions were incomplete. [University decision and catalog lineage](equivalency-data-gaps.md)

| Frozen item | SHA-256 |
| --- | --- |
| Factual catalog inspection | `edd639bc20e1d73570552bbc91ad592d0e8ad208f7888f3ba04e620c50f2f16d` |
| Masked training pairs and labels | `3347368dc76ecc6af707bbca1135c0fc01aafd7584824315795fab5888329b98` |
| Masked holdout features | `186e1102bae897cc967e0662d2d6758366160bd8b591c7f37212810972e3be` |
| Local holdout reference | `c0281e242e0c13b193779f0e7cc151f93d1f4eb28d8bef28348876edeebcf79a` |
| Separate USF feature-only probes | `85a4ad179141ca9412fbddc29ea335aa44aa0e707e2905fcaa670061c2b0decc` |
| Blind predictions | `7128a6173a17935f9415c71557b325336aa985137b31ec91cf7581fd093bd117` |

The Apache-2.0 model pins were `1110a243fdf4706b3f48f1d95db1a4f5529b4d41` for the [sentence encoder](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2) and `233902d25c440f23af6f7d6e94d2946bac0bee0a` for the [cross-encoder](https://huggingface.co/cross-encoder/ms-marco-MiniLM-L6-v2). The [aggregate receipt](headline-ablation-receipt.json) records measurements. Raw catalog pages, masked features, and model output remain local. [Decision record](../adr/0017-scns-identity-pilot.md)
