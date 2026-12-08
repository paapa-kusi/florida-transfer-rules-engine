# Independent Defense & Falsification Audit: SCNS Descriptor Audit (`4b4b7d0`)

- **Reviewer:** Independent cross-family review (Gemini)
- **Target under audit:** Commit `4b4b7d0` (preregistration `1f20dcb`, extraction `aea2bb7`, scoring `0b912e1`) on `t3/scns-identity-audit` in `/Users/paapakusi/.t3/worktrees/transfer-pathway/t3-183b6256-44bf3a0d1e6b6448`
- **Overall verdict:** **REVISE** — Core H1 retrieval result (`113/146` vs `97/146`), bit-for-bit reproducibility, and official-PDF catalog-copy anomaly (`IRSC RET 2264C`) **PASS**; H2 enrichment passes its preregistered bar with real clustering/sampling caveats; concrete masking-leak, reproducibility-script, tie-bug, and wording items require revision before promotion.
- **Preservation:** Author tree (`4b4b7d0`), existing data/evidence, `showcase/` UI, and protected 96-case materials were left completely untouched. Zero network requests, zero forms submitted, zero paid APIs, and zero raw catalog prose committed.

---

## 1. Exact Local Reproduction (PASS)

All checks ran read-only against the pinned local PDFs (`irsc-2024-25.pdf`, `hcc-2024-25.pdf`), pinned MiniLM ONNX model/tokenizer, and author code/cache using the local `.venv`.

| Check | Reported (`4b4b7d0`) | Independently Reproduced | Status |
| --- | --- | --- | --- |
| Unit tests (`test_records.py`) | 6 tests | 6/6 OK (`0.001s`) | **PASS** |
| Preregistration immutability (`1f20dcb` → `4b4b7d0`) | Nothing above `---` edited | Verified via `git diff 1f20dcb 4b4b7d0` (append-only) | **PASS** |
| Split disjointness vs 16 training + 6 pilot prefixes | 0 overlap | 0 overlap in eligible or evaluated sets | **PASS** |
| Input & artifact SHA-256 pins (9 files) | Pinned in `scns-descriptor-audit-results.json` | 9/9 exact matches | **PASS** |
| Fresh PDF re-extraction (`eligible.json`) | `9130da2e00d1…` (IRSC 705, HCC 784, 158 shared) | Bit-for-bit exact SHA-256 match (`9130da2e00d1…`) | **PASS** |
| Fresh BM25 + ONNX MiniLM re-scoring (`predictions.json`) | `fc6ed2957963…` | Bit-for-bit exact SHA-256 match (`0.00e+00` float delta, 0 rank diffs) | **PASS** |
| Primary H1 (`IRSC→HCC`, `n=146`, 54 prefixes) | MiniLM `113/146` (77.4%, MRR 0.857) vs BM25 `97/146` (66.4%, MRR 0.773); `+11.0 pp` `[+4.7, +17.6]` | Exact match (`+10.96 pp`, boot95 `[+4.65, +17.57]`; 10k resamples `[+4.46, +17.61]`; exact McNemar 25 vs 9, two-sided `p=0.0090`) | **PASS** |
| Secondary H1 (`HCC→IRSC`, `n=146`, 54 prefixes) | MiniLM `111/146` (76.0%) vs BM25 `100/146` (68.5%); `+7.5 pp` `[+0.7, +14.2]` | Exact match (`+7.53 pp`, boot95 `[+0.70, +14.18]`) | **PASS** |
| Primary H2 (`D` rate, `33` errors vs `33` controls) | `12/33` vs `1/33`, `+33.3 pp` Newcombe `[+14.6, +50.5]`, Fisher `p=0.0006` | Exact match (`p=0.000601`); `D∪X`: `13/33` vs `1/33`, `+36.4 pp` `[+17.2, +53.5]` | **PASS** |
| RTE-dropped H2 (`D` rate) | `7/26` vs `1/32`, `+23.8 pp` `[+5.5, +43.1]`, `p=0.012` | Exact match (`p=0.0118`, falls below 25 pp bar) | **PASS** |
| Exploratory lowest-33 cosine & retest | `13 D, 0 X, 20 S, 0 U`; overlap `20`; retest `11/11` | Exact match (`cutoff <= 0.6635`, no tie; `20` errors + `2` controls + `11` unlabeled; `11/11` retest) | **PASS** (code missing) |

---

## 2. Falsification Audit of `113/146` vs `97/146` (H1)

Every major attack vector was tested directly against the exact local inputs; **none overturned MiniLM's lead over BM25**, though several real boundary caveats and minor defects emerged:

| Attack Vector | Test Run | Measured Result | Verdict |
| --- | --- | --- | --- |
| **Identical / copy-paste cross-college descriptions** | `SequenceMatcher` across all 146 IRSC–HCC pairs; within-institution duplicate sweep | Only `2/146` pairs have description similarity `>=0.85` (`HUM\|020\|`, `THE\|000\|`). On `<0.40` pairs (`137/146`), MiniLM still leads `105/137 (76.6%)` vs BM25 `89/137 (65.0%)`. (`43/146` share exact masked titles: MiniLM `42/43` vs BM25 `31/43`; `103` differing-title pairs: `71/103` vs `66/103`.) Within-institution boilerplate exists (e.g., HCC `FFP2401/2402` and `MUN1410–1440` at `1.0`), adding hardness rather than inflation. | **PASS** |
| **Title vs description vs prereq reliance** | 3 full MiniLM + BM25 ablations on exact 146 queries | **Description-only (no titles):** MiniLM `90/146 (61.6%)` vs BM25 `76/146 (52.1%)`, `+9.6 pp [+1.25, +19.2]`. **Title-only:** MiniLM `107/146 (73.3%)` vs BM25 `100/146 (68.5%)`, `+4.8 pp [-3.31, +13.39]`. **Prereqs/coreqs stripped:** MiniLM rises to `116/146 (79.5%)` vs BM25 `97/146 (66.4%)`, `+13.0 pp [+7.50, +18.71]`. Prereqs were noise, not a cheat; titles drive ~16 pp of absolute top-1 while descriptions drive MiniLM's edge over BM25. | **PASS** (qualify title role) |
| **Residual course identifiers & banner leaks** | Regex sweep across all 1,489 `model_text` records + strict masking re-score | **Defect found:** Hyphenated codes slipped past `CODE_TOKEN` and `score.py`'s leak assertion in 6 eligible records, including 3 primary-146 queries (`IRSC` `RET2832`, `SPN1121`, `SPN2220`) plus `MCB2010L`, `MCB3023L`, and `HCC` `ARC2304`. Two section banners leaked (`IRSC` `MUT2117` in primary-146, `OCE2001`), and 10 eligible records kept institution names (`HCC` `EMS1119` in primary-146). None matched an unmasked code on the HCC side; strict masking keeps BM25 at `97/146`. Zero records exceeded MiniLM's 256-token truncation limit. | **REVISE** (fix regex/banner) |
| **BM25 target-corpus IDF & `[COURSE]` tokenization** | Refit BM25 on HCC target-only (`784` docs), prefix-only, and with `[COURSE]` stripped | Reported (`IRSC+HCC`, `[COURSE]`→`"course"`): `97/146` (MRR `0.773`). Target-only HCC: `97/146` (`0.774`). Target-only + `[COURSE]` stripped: `97/146` (`0.775`). Prefix-pool-only: `81/146` (`0.718`). No target-corpus artifact depressed BM25. | **PASS** |
| **Same-prefix shortlist & excluded candidates** | Full-catalog HCC (`784` candidates) + expanded same-prefix pool including excluded HCC records (median pool `14`) | **Full-catalog (no prefix shortlist):** MiniLM `103/146 (70.5%, MRR 0.801)` vs BM25 `85/146 (58.2%, MRR 0.668)`, `+12.3 pp [+4.00, +21.26]`. **Expanded same-prefix (+excluded HCC):** MiniLM `111/146 (76.0%)` vs BM25 `93/146 (63.7%)`, `+12.3 pp [+5.36, +19.53]` (MiniLM lost only 2 hits, both to excluded HCC `RTE` practica). IRSC's 18 `duplicate_identity_within_institution` exclusions are genuine PDF duplicates/collisions (1 shared with HCC: `ETI\|701\|`). | **PASS** |
| **Prefix concentration & clinical-course boundary** | Drop top-contributing prefixes (`RET`, `DES`, `RTE`) | `RET` contributed `+4` of the `+16` net lead via `RET\|832\|`–`RET\|835\|` ("Clinic" I–IV slipped past `EXCEPTION_TITLE`'s `"clinical"`). Dropping all of `RET` leaves `+8.7 pp [+3.51, +13.87]`; dropping `RET`+`DES` leaves `+7.6 pp [+2.13, +12.90]`; dropping `RTE` leaves `+11.0 pp [+4.42, +18.44]`. | **PASS** (note `RET` clinics) |
| **Post-hoc parser/code changes & latent bugs** | Inspect `1f20dcb..4b4b7d0` diffs and `score.py` edge cases | (1) Commit `0b912e1` widened `CODE_TOKEN` to `[0-9]{4,5}[A-Za-z]?` post-extraction (for `IRSC` `NUR1021C`/`NUR1034C`) without noting it in Results. (2) `EXCEPTION_TITLE` added `topics in` beyond prereg text (excluded 1 extra HCC course `ARC2164C`); 3 zero-credit records (incl. `IRSC` `SLS1501`) survived `non_credit_units`. (3) `score.py` line 98 tie-breaker favors `gold` while `rank_of_gold` penalizes ties — triggered on `HCC→IRSC` BM25 `ETS\|542\|` (`top1=False`, `chosen=ETS\|542\|`; 0 ties in primary `IRSC→HCC` or MiniLM). (4) `IRSC→HCC` and `HCC→IRSC` share `141/146` queries and differ on 5 singletons each (including `TPA\|290\|`). | **REVISE** |
| **Deterministic gold limitations** | Audit level digits, credits, and H2 noise in the 146 gold pairs | `54/146` pairs differ in SCNS level digit; `29/146` differ in printed credits (`7/12` D-errors vs `5/32` S-controls). Because `>=16` of the 146 shared-code pairs exhibit content divergence (`D`) or catalog-copy error (`X`), SCNS-code equality is a noisy upper bound for purely semantic matching and says nothing about credit acceptance. | **REVISE** (keep caveats prominent) |

---

## 3. Official PDF Inspection of Alleged Duplicate (`IRSC RET 2264C` vs `RET 2414C`) (PASS)

Direct visual rendering and bounding-box inspection of `irsc-2024-25.pdf` page 283 (and `hcc-2024-25.pdf` page 315) confirm:
- **Not a PyMuPDF reading-order or column-merge defect:** Page 283 is a clean two-column layout. `RET 2264C - Mechanical Ventilation with Lab (3 credits)` appears in the left column (`x0=54.0, y0=240.4`), and `RET 2414C - Pulmonary Function Studies with Lab (3 credits)` appears at the top of the right column (`x0=328.3, y0=71.4`).
- **Confirmed source-text duplication:** The published IRSC PDF genuinely prints pulmonary-function testing text under `RET 2264C`, with exact `SequenceMatcher` ratio `0.9525` against `RET 2414C` (differing only in the opening verb phrase, minor typo spacing, and corequisite code). HCC p. 315 `RET 2264C` (`5 Credits`) describes mechanical ventilation, while HCC p. 315 `RET 2413C` (`2 Credits`) describes pulmonary diagnostics.
- **Boundary compliance:** Correctly treated as a candidate catalog copy inconsistency in the published edition — **not** an SCNS misclassification and **not** a statement about credit transferability.

---

## 4. H2 Divergence Triage, Cluster Sensitivity, Blinding, Exploratory Cutoff & Annotation Claims (REVISE)

- **Blinding (`adjudication-blind.json`):** Clean — zero course-code or institution-name leaks; median masked pair lengths comparable (`602` vs `687` chars). However, `adjudication2-blind.json` was not preserved, and no committed script reproduces `exploratory.json`, `adjudication2-key.json`, or the RTE-dropped sensitivity calculation.
- **Cluster sensitivity & prefix imbalance:**
  - Independent prefix-cluster bootstrap (10,000 resamples across the 34 H2 prefixes) still excludes 0: **all 66** `[+11.0, +52.9] pp` (`P(diff<=0)=0.0012`); **excluding RTE** `[+6.7, +43.3] pp` (`P(diff<=0)=0.0036`).
  - However, unconditional control sampling produced heavy prefix imbalance: errors span 17 prefixes, controls span 25 prefixes, and **only 8 prefixes overlap**. Within shared prefixes excluding RTE (7 prefixes), D rates are `3/10 (30.0%)` vs `1/14 (7.1%)` (`Fisher p=0.178`, underpowered).
- **Exploratory lowest-33 cosine cutoff (`<=0.6635`):**
  - Reproduces `13 D, 0 X, 20 S, 0 U` (`20` overlap with errors, `2` controls, `11` unlabeled).
  - **Two nuances missing from the report:** (a) the lowest-33 set is **equally RTE-clustered** (`7` RTE pairs, `5 D`), and (b) raw cosine **missed the catalog-copy anomaly `RET 2264C`** (cosine `0.6951`, rank `#43/146` because its heading matched HCC while its body pulled rank #1 to HCC `RET 2413C`), which rank-error caught.
- **Independent annotation claims (cross-family check):**
  - Both adjudicators were same-family (Claude) subagents, not human faculty or cross-family reviewers. Calling the adjudicator "an independent reader" in the preregistered wording boundary (line 80) is overstated relative to the honest disclosure in the Results section (line 146).
  - The `11/11` retest sampled 3 unmistakable `D` items (`DES\|051\|`, `NUR\|205\|C`, `TPA\|290\|`) rather than borderline `D`/`S` cases, with no committed selection script/seed.
  - Cross-family Gemini inspection of the masked pairs supports the clear divergences (`DES\|051\|`, `NUR\|205\|C`, `RET\|274\|C`, `RTE\|000\|`, `RTE\|457\|`, `RTE\|503\|`, `RTE\|513\|`, `RTE\|523\|`, `SLS\|101\|`, `TPA\|290\|`, `CGS\|821\|`, `RET\|264\|C` X, `MUT\|112\|`/`117\|` U), while flagging borderline rubric calls (`COP\|030\|`, `CJL\|130\|`, `RTE\|523\|L`, and 0-credit `SLS\|501\|` labeled `S`).

---

## 5. Required Revisions Before Promotion

1. **Fix masking & parser gaps** (`records.py`): mask hyphenated course codes (`[A-Z]{3}[ \t\-–]*[0-9]{4,5}[A-Za-z]?`), tighten `BANNER` for no-space hyphens (`MUY- HUMANITIES`), document the post-extraction `0b912e1` `CODE_TOKEN` edit, and note the 4 `RET` "Clinic" and 3 zero-credit survivors.
2. **Fix tie-breaking & clarify directional sets** (`score.py` + report): align `chosen` tie-breaking with `rank_of_gold` (prefer non-gold on exact ties so `chosen != gold` when `top1=False`) and note that `IRSC→HCC` and `HCC→IRSC` share `141/146` queries (5 singletons each).
3. **Commit exploratory & sensitivity code**: add a reproducible script for `exploratory.json`, `adjudication2-key.json` (with deterministic retest selection), and the RTE-dropped / prefix-clustered H2 checks, and retain `adjudication2-blind.json` locally.
4. **Tighten H2 & exploratory wording**: replace "independent reader" with "blinded same-family LLM adjudicator (not human faculty)"; disclose the 8-prefix error/control overlap; note that lowest-33 cosine is also RTE-clustered and missed `RET 2264C` (`X`).

---

## 6. Defensible Headline Wording

> **On two held-out Florida college catalogs (IRSC and HCC 2024–25; 146 same-prefix queries across 54 unseen prefixes), zero-shot `all-MiniLM-L6-v2` matched published course titles and descriptions to their shared SCNS identity at 77.4% top-1 (113/146, Wilson 95% 70.0–83.4%), outperforming BM25 (97/146, 66.4%) by +11.0 pp (prefix-cluster bootstrap 95% CI [+4.7, +17.6]); the lead persists without titles (+9.6 pp), without prerequisites (+13.0 pp), and across the full 784-course target catalog (+12.3 pp). In blinded same-family LLM adjudication, rank misses were enriched for content-divergent pairs over top-1 hits (12/33 vs 1/33; +33.3 pp, prefix-cluster 95% CI [+11.0, +52.9]), though 5 of 12 came from radiography (`RTE`) sequence splits (without `RTE`: 7/26 vs 1/32, +23.8 pp) and a plain lowest-33 cosine cutoff yielded comparable divergence yield (13 `D`, also `RTE`-clustered) while missing one verified catalog-copy anomaly (`IRSC RET 2264C`, p. 283). These results flag review candidates only; they are model-adjudicated and establish neither SCNS misclassification nor credit-transfer decisions.**
