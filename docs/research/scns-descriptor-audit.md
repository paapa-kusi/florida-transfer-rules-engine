# Do encoder errors on SCNS identity point at numbering problems?

Status: **preregistered** (written and committed before any record was extracted from the IRSC/HCC catalogs and before any model scored them). The results section is appended after the run and must not edit anything above it.

## The one idea

A small, untuned sentence encoder that matches a course to its statewide identity across two held-out colleges will mostly succeed. The interesting part is its failures. When the encoder ranks the same-numbered course below another course, the two colleges may be using one SCNS number for visibly different content. If so, encoder errors give an inexpensive way to find numbering-audit candidates.

## Closest primary result and where it stops

- **Kwak, Adelkar and Pardos (arXiv 2601.05666, 2026).** Course-to-course articulation at 52 SUNY institutions, 156,968 faculty-established articulation pairs, SBERT and LLM embeddings plus per-college alignment. They evaluate with "a 5-fold cross-validation strategy" over articulation pairs. The paper does not say the folds hold out institutions. Its error discussion covers spurious lexical matches and boilerplate. It does not test whether model errors locate problems in the articulation labels. The paper mentions common course numbering only as a possible application. https://arxiv.org/abs/2601.05666
- **Kim et al. (EDM 2025 poster).** Off-the-shelf embeddings plus classical classifiers on ASSIST articulations for five SFSU courses. They used an 80/20 split with no institution or course disjointness, and report no label error analysis. https://educationaldatamining.org/EDM2025/proceedings/2025.EDM.poster-demo-papers.282/index.html
- **This repo's SCNS pilot ([report](../copilot/scns-identity-pilot.md), [ADR 0017](../adr/0017-scns-identity-pilot.md)).** Zero-shot MiniLM got 9/9 two-way choices (Wilson 70.1–100%), BM25 got 8/9. Inputs were hand-written factual summaries composed with identities visible. Nine choices cannot measure error behavior.

**Gap.** No result tests description-to-identity matching on institutions fully held out, against an identity assigned by a statewide committee rather than by per-institution articulators. No result tests whether the model's errors are enriched for content divergence under a shared number. The repo pilot is also too small and too curated to have errors to study.

## Falsifiable experiment

### Data (reserved, never scored before)

- IRSC 2024–25 (PDF pp. 177–294) and HCC 2024–25 (PDF pp. 206–329). The pinned SHA-256s and robots receipts are in the read-only publish checkout under `build/copilot/scns-candidate-sources/`. No new catalog downloads.
- The 184 regex heading overlaps in `heading-overlap.json` are **candidates, not labels**. This run re-extracts from the PDFs and reports how its count differs.
- Raw prose stays in `build/research/scns-descriptor-audit/` (gitignored). Git receives only aggregates, course codes, and hashes.

### Records and labels

1. Records are extracted by heading. A record runs from its heading to the next recognized heading, across page breaks, with running page headers removed. ADR 0018's hard-boundary rule is followed.
2. Identity key = prefix + last three digits + lab suffix (`C`/`L`). The level digit is ignored, per the SCNS rule printed on IRSC p.174 and HCC p.200.
3. Exclusions (fixed now):
   - prefixes in the split reservation's training list (16) or previous-pilot list (6);
   - numbers `x900–x999`; numbers with a leading `0` (career or developmental); `(N)` non-transfer records; hour-based (non-credit) records;
   - the printed exception classes: titles naming special topics, internship, practicum, clinical, co-op, study abroad, seminar, independent study, or honors; `H`-suffix honors variants; applied performing arts prefixes `MVB MVH MVJ MVK MVO MVP MVS MVV MVW DAA` and `TPP` 000–299; criminal-justice academy prefix `CJK`;
   - descriptions under 8 words; cross-references ("same as", "same course description as");
   - any identity key appearing more than once within an institution.
4. A positive is an identity key present at both colleges after exclusions. The candidate pool for a query is every HCC record with the same prefix. A query needs at least one different-identity candidate. A different identity is a contrast only. It is **not** a credit denial.

### Model input

Title and description. All course-code tokens are masked to `[COURSE]`. Credit and hour lines are removed. Prerequisite and corequisite sentences are kept, but their codes are masked.

### Arms (no tuning, no hyperparameter search)

- **A0 BM25.** Okapi with `rank_bm25` defaults, lowercase alphanumeric tokens, fit on all eligible records from both colleges.
- **A1 MiniLM.** `sentence-transformers/all-MiniLM-L6-v2`, revision `1110a243fdf4706b3f48f1d95db1a4f5529b4d41`, ONNX export, CPU, max 256 tokens, mean pooling, L2 normalization, cosine score.

No fine-tuning. The pilot's LoRA added zero hits, and an Intel Mac has no supported torch wheel. Alienware is not needed.

### H1: can it predict identity?

Primary direction is IRSC→HCC. HCC→IRSC is reported as secondary.

| Outcome | Rule |
| --- | --- |
| Supported | A1 top-1 ≥ 70% and Wilson 95% lower bound ≥ 60% |
| Falsified | A1 top-1 < 50% |
| Otherwise | Inconclusive |

Also reported: chance (mean 1/pool size), A0 versus A1 with a paired prefix-cluster bootstrap 95% CI (2,000 resamples, seed 20261208), and MRR. A1 is called better than BM25 only if the CI excludes 0.

### H2: are its errors useful for numbering audit?

1. **Errors** = A1 IRSC→HCC queries whose gold record is not ranked first, capped at 40 by seeded hash. **Controls** = an equal number of top-1-correct queries, also by seeded hash. The seed string is `scns-descriptor-audit-v1:<code>`.
2. A fresh adjudicator receives the shuffled same-identity pairs under opaque IDs. It sees the two titles and descriptions, codes masked. It does not see model scores, ranks, the error/control status, or this hypothesis.
3. The adjudicator labels each pair with one rubric label:
   - **D**: material content divergence (different principal subject, level or scope)
   - **X**: extraction defect on either side
   - **S**: same course content in different words
   - **U**: too generic to tell
4. The primary statistic is the D rate in errors minus the D rate in controls, with a Newcombe 95% CI and one-sided Fisher exact test.

| Outcome | Rule |
| --- | --- |
| Supported | Difference ≥ 25 pp, CI excludes 0, and Fisher p < 0.05 |
| Falsified | Difference ≤ 10 pp or CI includes 0 |

Also reported: D∪X (errors useful for extraction QA rather than numbering), and descriptive types of what the encoder chose instead (sequence sibling, lab/lecture partner, other).

### Wording boundaries

- A D label means an independent reader judged the two published descriptions divergent. It is a candidate for numbering review. It does **not** verify that SCNS misclassified a course, and it says nothing about credit acceptance.
- The adjudicator is a language-model subagent, not a human faculty committee. Its labels are model-adjudicated.
- Both catalogs are one edition each. Rows within a college are correlated.

### Kill and blocker conditions

- If fewer than 30 eligible positives survive extraction, report a lower bound and counterexamples instead of H1/H2 verdicts.
- If H1 errors number fewer than 8, H2 is underpowered. Report the errors individually as governed counterexamples and make no enrichment claim.

---

## Results (appended after the run; nothing above was edited)

**New finding.** On two colleges that no model or rule had seen, an untuned MiniLM matched a course to its same-identity partner 77% of the time among a median of 10 same-prefix courses. A blinded reader judged the course content divergent in 12 of its 33 misses and in 1 of 33 hits. Five of those 12 come from radiography sequences, where the two colleges split the same sequence's body regions differently across numbered courses. An exploratory check suggests the audit signal comes from low cross-college similarity under a shared number. Rank errors did not beat a plain similarity cutoff.

Aggregates and hashes: [scns-descriptor-audit-results.json](scns-descriptor-audit-results.json). Code: [research/scns_descriptor_audit/](../../research/scns_descriptor_audit/). Commits: preregistration `1f20dcb`, then extraction, then scoring with predictions sealed before adjudication.

### Extraction

Headings found: IRSC 1,224, HCC 1,310. After the preregistered exclusions, eligible records were IRSC 705 and HCC 784, with **158 shared identity keys**. The regex heading-overlap count was 184. That number is a candidate count, not a label set.

Two parser defects were found and fixed before any scoring:
- A prerequisite line ending in a bare course code was being read as a heading.
- Titles containing parentheses were dropped.

146 shared keys had at least one same-prefix contrast. They span 54 prefixes.

### H1: supported

IRSC→HCC, 146 queries, chance 16.3%:

| Arm | Top-1 | Wilson 95% | MRR |
| --- | ---: | --- | ---: |
| BM25 | 97/146 (66.4%) | 58.4–73.6% | 0.773 |
| MiniLM, zero-shot | **113/146 (77.4%)** | **70.0–83.4%** | 0.857 |

MiniLM − BM25 = +11.0 pp. The prefix-cluster bootstrap 95% CI is [+4.7, +17.6].

The secondary direction, HCC→IRSC, shows MiniLM at 111/146 (76.0%, 68.5–82.2%) and BM25 at 100/146. The difference is +7.5 pp [+0.7, +14.2].

Encoding 1,489 records took 46.4 s on a Mac CPU (i9-9880H, ONNX). Cost was $0.

### H2: supported by the preregistered rule, with caveats

The adjudicator was a fresh language-model subagent. It saw only masked text pairs under opaque IDs.

| Group | D | X | S | U |
| --- | ---: | ---: | ---: | ---: |
| MiniLM errors (33) | **12** | 1 | 18 | 2 |
| Top-1 controls (33) | **1** | 0 | 32 | 0 |

D rate: 36.4% for errors (22.2–53.4%) and 3.0% for controls (0.5–15.3%).

- Difference: **+33.3 pp**, Newcombe 95% CI [+14.6, +50.5], one-sided Fisher p = 0.0006.
- D∪X: +36.4 pp [+17.2, +53.5].

D-flagged identities (codes only):
- errors: CGS x821, CJL x130, DES x051, NUR x205C, RET x274C, RTE x000, RTE x457, RTE x503, RTE x523, RTE x523L, SLS x101, TPA x290
- control: COP x030

Of the 12 D errors, 7 also show differing printed credits. Credits were not in the model input.

### Threats checked

- **Prefix clustering.** RTE supplies 7 of the 33 errors and 5 of the 12 D labels. With RTE dropped, D is 7/26 in errors and 1/32 in controls: +23.8 pp [+5.5, +43.1], p = 0.012. The effect survives but falls below the 25 pp bar. The radiography D cases look like **sequence-partition drift**: Procedures/Positioning I–III cover different body regions at each college under the same numbers. This is a pattern for a reviewer to examine. It is not shown to be an error.
- **Is "encoder error" just "low similarity"? (exploratory, not preregistered)** The 33 pairs with the lowest same-identity cosine overlap the 33 errors in 20 cases. After blind adjudication of the 11 unlabeled pairs, the low-cosine set has 13 D. The error set has 12 D and 1 X. Rank errors need no threshold but are **not a better filter** than a similarity cutoff in this data. The defensible claim is about low cross-college similarity under one number.
- **Adjudicator consistency.** A second fresh subagent re-labeled 11 earlier pairs (3 D, 8 S) blind and agreed on 11/11. Both adjudicators are the same model family as the builder. This is a consistency check, not human validation.
- **Extraction (X).** The single X is not a parser defect. On IRSC p.283 the printed text under "RET 2264C – Mechanical Ventilation with Lab" is 0.952-similar (SequenceMatcher) to RET 2414C "Pulmonary Function Studies with Lab" on the same page. This was verified against the page text. It is a candidate copy inconsistency in the published catalog.

### What this does not show

- SCNS says each institution "controls the title, credit, and content of its own courses" (IRSC p.174, HCC p.200). A D label is therefore a candidate for discipline-committee or registrar review. It is not a verified misclassification, and it is not a statement about credit acceptance.
- This is one edition of two colleges, and a language-model adjudicator, not faculty. No fine-tuning arm was run.

### Next layer and blocker

Next, compare the 13 D-flagged identities and RET 2264C against the **SCNS statewide course profiles**. A divergence counts as numbering-relevant only when one college's description departs from the profile. The SCNS lookup at scns.fldoe.org is a form-driven search, and AGENTS.md forbids submitting forms without item-level approval. **This step needs Paapa's explicit approval** for about 14 read-only profile lookups (robots to be checked first). Without that, the next cheapest step is a human read of the same 14 pairs from the local PDFs.

### Reproduce and handoff

```sh
python3 -m venv .venv && .venv/bin/pip install onnxruntime==1.23.2 tokenizers==0.22.2 numpy==2.3.5 pymupdf==1.27.2.3 rank_bm25==0.2.2
# model files: sentence-transformers/all-MiniLM-L6-v2 @ 1110a243…, onnx/model.onnx + tokenizer.json -> build/research/models/all-MiniLM-L6-v2/ (sha256 pinned in score.py)
.venv/bin/python -I research/scns_descriptor_audit/extract.py <publish-checkout>/build/copilot/scns-candidate-sources
.venv/bin/python -I research/scns_descriptor_audit/score.py
.venv/bin/python -I research/scns_descriptor_audit/h2.py <labels.json>
python3 -B -m unittest research/scns_descriptor_audit/test_records.py   # 6 tests, stdlib only
```

Local-only artifacts: `build/research/scns-descriptor-audit/`. It holds the records, eligible set (sha `9130da2e…`), predictions (sha `fc6ed295…`), the blind sets, keys and labels (sha `81265974…`, `adjudication2-labels.json`), `h1.json`, `h2.json` and `exploratory.json`. Raw prose and adjudicator reasons stay out of Git.

Remaining concerns:
- The adjudicator is not human.
- The RTE cluster dominates the D labels.
- The exploratory baseline was run after unblinding.
- The parser still skips 20 IRSC and 1 HCC line-start headings that lack a parseable units clause. Boundaries prevent bleed.

## Independent defense and follow-up

Gemini reproduced extraction and scoring byte for byte from the pinned catalogs and model and returned **revise**. The original scorer left hyphenated course codes in six eligible records, with three on the primary query side. The review also found two section banners and some institution names. The masking pattern widened in `0b912e1` after extraction. The implemented `topics in` exclusion exceeded the preregistered title rule and omitted one HCC record. Case-insensitive masking also removes code-shaped phrases such as “the 2009.” The defense counted four such records. Both arms use the same masking. Four clinic courses and three zero-credit records survived the original exclusions. The two directions share 141 of their 146 identities. The reverse BM25 arm contains one exact tie where the saved chosen key and the conservative rank disagree. Its published hit count uses the conservative rank.

On the same eligible corpus, an exploratory rerun masked hyphenated course codes and institution names for both arms. MiniLM retained 113/146 against BM25's 97/146, a gain of 11.0 percentage points (paired prefix-bootstrap 95% interval +4.7 to +17.6). The reverse totals also held at 111/146 against 100/146. The reviewer separately reproduced a lead when dropping titles (+9.6 points), dropping prerequisites (+13.0 points), and searching all 784 eligible receiving courses (+12.3 points). Those are sensitivity checks on the same evaluation cohort. [Independent defense](scns-descriptor-audit-defense.md)

The divergence labels came from blinded same-family LLM adjudicators. The 11-pair retest selected clear examples and measures agreement on those examples. Errors and controls share only eight prefixes. Within the seven shared prefixes outside radiography, divergence was flagged in 3/10 errors and 1/14 controls. The exploratory lowest-33 cosine rule produced 13 divergence flags, including five radiography cases, and missed the RET 2264C catalog anomaly that rank-error triage surfaced. The second labeler's blind input file was not saved. The saved labels and mapping support recounting all reported exploratory yields.

From the research branch, set `AUTHOR_CHECKOUT` to the original SCNS worktree. The commands read the pinned corpus and print aggregates.

```sh
"${AUTHOR_CHECKOUT}/.venv/bin/python" -B research/scns_descriptor_audit/strict_mask_check.py "${AUTHOR_CHECKOUT}"
python3 -B research/scns_descriptor_audit/triage_check.py "${AUTHOR_CHECKOUT}/build/research/scns-descriptor-audit"
```

## Hardened extraction and ranking replay

A second exploratory replay re-extracted both catalogs with the defense fixes. The extractor removes section banners without a space before the dash and excludes clinic titles and all-zero credit units. Both rankers mask hyphenated course codes and school names. Exact top-score ties have no selected record, and the conservative rank continues to count those ties against top-one accuracy.

The primary cohort has 141 queries across 54 prefixes. MiniLM ranks first on 108/141 (76.6%, Wilson 95% interval 69.0–82.8%), and BM25 ranks first on 97/141 (68.8%, 60.7–75.9%). The paired prefix-bootstrap interval for the +7.8 percentage-point difference is +2.8 to +12.8 points. In reverse, the counts are 111/141 and 99/141. The hardened corpus changes membership and candidate pools. The difference from the original 146-query experiment is a sensitivity result with several corrections applied together. The original triage labels describe the original cohort. [Aggregate replay](scns-descriptor-hardened-results.json)

The original scripts are preserved at `dcda53d` for reproducing the initial results with the original scratch inputs. The extraction and scoring commands use the hardened scripts in the current branch. The masking check and triage recount read the original cohort. They use its saved eligible-set hash and judgments. The second adjudicator's original blind input and selection procedure remain unavailable. The paper's claims use the saved adjudication, with the same-family and sampling limits documented in the defense.
