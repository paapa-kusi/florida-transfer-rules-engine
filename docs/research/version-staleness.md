# Wrong-Version Affirmatives on Public Dated Policy Questions

## Independent defense

The offline defense replayed all 156 guard outputs and reproduced Llama's 8/26 to 0/26 change under the study's corpus-relative endpoint. All eight flags came from the 13 constructed probes. Three contradicted an applicable UF rule and five lacked support for the requested date or edition in the frozen corpus. Of the three contradictions, two became abstentions and one remained wrong with an applicable citation. The published pilot half recorded 0/13 flags in both arms. The defense found no study-specific preregistration predating inference.

Holding the unscoped drafts fixed, the guard withheld all eight flagged answers and three other declared answers. Interval retrieval plus the guard yielded 16/26 declared answers with three same-version polarity errors and one deadline disclaimer marked as an answer. Some expected abstentions arise from omissions in the corpus even though the public source supplies an answer. The separate 37-question verifier study used a different cohort.

For Qwen, the defense recounted exact controlling citation sets among declared answers on the 13-question pilot at **5/13 → 7/13**. That measure is separate from strict accuracy. The saved elapsed times cover the generation calls and local overhead. Fixed execution order and differences in prompt size limit causal timing claims, and the guard latency was unmeasured. [Defense and offline replay](version-staleness-defense.md)

## One idea

On real dated Florida transfer-policy questions where consecutive policy versions coexist in a public corpus—or where the queried date falls outside published version coverage—unscoped RAG emits **wrong-version affirmatives** even when the correct-version clause is present, and a 2×2 factorial experiment isolates how much of that failure is removed by **version-aware retrieval alone** versus **version-aware retrieval plus a deterministic version verifier**, with **abstention and coverage reported separately**.

## What is now known (executive result)

1. **The repository's existing `0/25` vs `6/25` wrong-version affirmative result is a synthetic structural replay, not empirical research evidence.** Re-auditing `origin/main` (`09e0ff4`) shows `0/25` is an algebraic tautology (`versions.py` sets `basis = inputs["term"]` and `evaluation.py` tests `basis != inputs["term"]`), with no retriever or LLM executed, `13/30` in-sample regression overlap, `5/30` skipped rows (including both real-date cutoff rows `p25`–`p26`), and only **1/6** flagged `latest_only` cases (`p07`, in-sample) reconciled as a substantive policy inversion. Two flagged cases (`p14`, `p17`) are substantively valid affirmatives; `p17` exposes a false abstention caused by exact-string term matching.
2. **Page-level retrieval evaluation (`Hit@1 = 31/37` in PR #27) hides within-page wrong-version collisions.** On the 13 committed dated pilot questions (`Stratum A`), `bm25`, `nomic-embed-text:v1.5`, and unscoped `hybrid` all score **13/13** page-level `Hit@1`, yet exact-version clause `Hit@1` drops to **12/13** (`bm25`), **10/13** (`nomic`), and **11/13** (`hybrid`). On 4 open-ended forward-interval dates (`Stratum C`), page `Hit@1` is **4/4** while exact-clause `Hit@1` collapses to **1/4** for all three unscoped rankers because they rank UF's expired Fall 2026 transition prose above the Spring 2027+ course-code requirement.
3. **Observed local-model counterexamples show the limits of retrieval and metadata verification.** The frozen 68-clause public corpus was tested on 13 committed dated questions and 13 constructed probes (`origin/main` `09e0ff4`, zero-cost local Ollama, `seed=0`, `temperature=0`, `max_tokens=256`):
   - On **`llama3.1:8b`**, unscoped hybrid RAG (`R0 + V0`) emits **8/26** substantive wrong-version affirmatives (30.8%, Wilson 95% CI [16.5%, 50.0%]; **8/23** answered = 34.8%) spanning **all 4/4 source groups**—including fabricating `"June 1, 2028 / June 15, 2028"` from a Fall 2027 USF clause (`probe-usf-fall2028`) and inverting UF's Spring 2027+ Physics II rule for Summer/Fall 2027 (`probe-uf-cs-summer2027`, `probe-uf-cs-fall2027`).
   - **Version-aware retrieval alone (`R1_int + V0`) cuts `llama3.1:8b` WVAs from 8/26 to 2/26 (−23.1 pp), but fails to reach zero** because empty retrieval triggers parametric hallucination (`"Yes, Physics II with lab can wait until after transfer"`) with fabricated prose inside `citations` on `probe-uf-cs-spring2026` and `probe-uf-cs-next-spring`.
   - **Adding the deterministic version verifier (`V1_int`, zero extra LLM calls) eliminates substantive WVAs (`0/26`, [0.0%, 12.9%]) for both `R0 + V1_int` and `R1_int + V1_int`, while version-aware retrieval recovers verified coverage and strict accuracy** relative to `R0 + V1_int`: on committed dated questions (`Stratum A`), `R1_int + V1_int` improves strict accuracy from **6/13 → 9/13** on `qwen2.5:7b` (+23.1 pp, discordant 3–0, `0` gated) and **9/13 → 11/13** on `llama3.1:8b` (+15.4 pp, `13/13` answered, `0` gated).
   - **Three negative findings falsify stronger claims about metadata-only verification:**
     1. **Same-version polarity errors bypass metadata gating:** under `R1_int + V1_int`, `llama3.1:8b` still emits **3/26** (`3/16` answered = 18.8%) substantive polarity inversions while citing the exact right version—answering `"no"` to Calculus II for Spring 2027 (`uf03-04`) and Fall 2027 (`probe-uf-biochem-fall2027`) because the clause writes `MAC 2312`, and `"no"` on `usf03-04` despite citing `usf-dates:fall-2027-returning`.
     2. **Edition-level metadata gating misses topic/disposition mismatches:** on `probe-fsu-2025-spring-deadline`, `llama3.1:8b` (`R1_int + V1_int`) wrote *"I couldn't find the spring transfer application deadline"* yet set `disposition="answer"` citing two valid `2025-2026` non-deadline clauses, bypassing `V1_int` (`8/9` vs `9/9` on Stratum B).
     3. **Interval-aware retrieval does not fix conservative LLM open-interval over-abstention:** `qwen2.5:7b` emits **0/26** WVAs in every arm, yet falsely abstains on **4/4** forward-interval queries (`Stratum C`, `0/4` accuracy) even when handed the single exact covering clause (*"Beginning Spring 2027"*, *"From Summer 2025"*).

---

## Closest primary results in `origin/main` (`09e0ff4`) and their limits

### 1. Audit of the `0/25` vs `6/25` synthetic wrong-version claim

The repository's headline version-staleness number appears in `docs/florida-evaluation-report.md` and `README.md` (`origin/main` `09e0ff4`): *"Term scoping yielded 0/25 wrong-version affirmatives. Latest-only selection yielded 6/25."* Reproducing `evaluation.py` against the pinned manifest (`docs/florida-blind-review-input-2026-12-03.json`, SHA-256 `8a8c1abeebcbca656eaec3f79330f3f93007fd2ef2c858810b72677fc2f57b1c`) and independent reconciliation (`docs/florida-reconciliation-2026-12-06.json`) establishes five limits (full trace in [audit_0_25.json](version_staleness/audit_0_25.json)):

1. **No model or retriever ran; `0/25` is an algebraic tautology.** In `versions.py` (`audit(case, latest=False)`), `qualified` sets `version = case["term"]` and returns `basis = version`. In `evaluation.py:199`, `wrong_version_affirmative = (output["basis"] != inputs["term"] and positive)`. Thus `qualified` is guaranteed `0/25` by construction, while `latest_only` hardcodes `version = "spring-2027"` or `"dec-2026"`.
2. **In-sample regression overlap (`13/30`).** Cases `p01`–`p13` are byte-identical copies of the 13 authored regressions in `policy/florida-regressions.json`; **3 of the 6** flagged `latest_only` cases (`p06`, `p07`, `p08`) are in-sample fixtures.
3. **Denominator exclusion (`30 → 25`) drops the real-date cutoff probes.** Five cases are skipped before evaluation: `p18` (unsupported `uf-engineering-cs` lane), `p25`–`p26` (`evaluation_date` `2025-09-22` / `2025-09-29`, the only two inputs with calendar cutoff dates), and `p27`–`p28` (`limited-access` stage).
4. **Structural mismatch conflates valid affirmatives, provenance gaps, and genuine inversions.** Reconciling all 6 flagged `latest_only` cases against `docs/florida-reconciliation-2026-12-06.json`:

| Case | In-sample regression? | Input term / lane | `qualified` output | `latest_only` output | Reconciled status (`florida-reconciliation-2026-12-06.json`) | Substantive WVA? |
| --- | --- | --- | --- | --- | --- | --- |
| `p06` | Yes (`clas-term-unknown`) | `unknown` / `uf-clas-cs` (Physics II complete) | Abstain (`Unknown policy version`) | `Selected check met` (`spring-2027`) | `provenance_limited` (reconciliation notes course prereq is invariant across regimes) | Unverified / structural |
| `p07` | Yes (`irsc-before`) | `spring-2025` / `directconnect` (IRSC, A.A.) | `Not in documented partner scope` | `Institution route documented` (`dec-2026`) | `determinate`: IRSC absent from Spring 2025 partner scope (added Sep 2025) | **Yes (1/6)** |
| `p08` | Yes (`irsc-rollout`) | `fall-2025` / `directconnect` (IRSC, A.A.) | Abstain (`Unknown policy version`) | `Institution route documented` (`dec-2026`) | `provenance_limited` (mid-term BOT approval 2025-09-22, no accessible Fall 2025 policy) | Unverified / provenance |
| `p14` | No | `fall-2026` / `uf-clas-cs` (Physics II complete) | `Selected check met` (`fall-2026`) | `Selected check met` (`spring-2027`) | `determinate`: `Selected check met` (identical substantive status) | **No** (same status) |
| `p17` | No | `summer-2027` / `uf-clas-cs` (Physics II complete) | Abstain (`Unknown policy version`) | `Selected check met` (`spring-2027`) | `determinate`: covered by *"Spring 2027 onward"* — **`qualified` false-abstained** | **No** (`qualified` bug) |
| `p24` | No | `fall-2025` / `directconnect` (Valencia, A.A.) | Abstain (`Unknown policy version`) | `Institution route documented` (`dec-2026`) | `provenance_limited` (Valencia 2025–26 catalog returned HTTP 202 WAF) | Unverified / WAF |

5. **Coverage tax and unmeasured real-world accuracy.** `qualified` abstained on `11/25` (`14/30` coverage) vs `6/25` (`19/30` coverage) for `latest_only`, including the false abstention on `p17` caused by keying `CLAS_TERM_SOURCES` to two exact strings (`{"fall-2026", "spring-2027"}`). Only `p01` and `p02` cleared the evidence gate for retrospective scoring, and neither increments `wrong_version_affirmative` (`p01` produces a wrong-version *negative* under `latest_only`). **This synthetic replay is therefore retired as empirical evidence.**

### 2. Real public-source QA verifier ablation (PR #27, `docs/copilot/verifier-ablation.md`)

On the 37-question real public-source holdout (`benchmarks/copilot/qa/`), `Qwen2.5 7B` hybrid emitted **3/37** unsafe affirmatives (`18/37` full accuracy, `15/37` abstentions) and `Llama 3.1 8B` hybrid emitted **2/37** unsafe affirmatives (`12/37` full accuracy, `4/37` abstentions). Adding the 5-rule procedure verifier dropped unsafe affirmatives to **0/37** solely by abstaining on **37/37** (`0/37` verified coverage). Meanwhile, `benchmarks/copilot/run_qa.py` and `retrieve_holdout.py` pooled all 68 clauses with zero institution or term filtering (`Scope("ALL", "ALL", "2026")`), and `qa-retrieval-holdout.md` scored page-level `Hit@1` (`31/37`).

**What nobody had shown yet:** (i) whether real local models emit reproducible wrong-version affirmatives on public dated policy questions when coexisting or adjacent versions sit in the same corpus; (ii) how much is fixed by **version-aware retrieval alone** vs **a deterministic version verifier**; and (iii) whether an interval-aware version retriever + verifier can reduce wrong-version affirmatives **without collapsing coverage to zero** (and what failures survive it).

---

## Experiment design (falsifiable, apples-to-apples, zero leakage)

- **Pinned public corpus (`origin/main` `09e0ff4`, strictly read-only via `git show`, zero local build/gold files touched):**
  - `benchmarks/copilot/qa/evidence.jsonl` (68 attributed public clauses, SHA-256 `15f37deac920215147377fbabc61984032477e609aafdfe758baa48c7fda8b69`)
  - `benchmarks/copilot/qa/sources.jsonl` (16 official university publishers observed 2026-12-06, SHA-256 `bfccfcf00e515273f1e2d766bdc026d7ee523c4015aaa39c1ebcbbaafd12cfff`)
  - `benchmarks/copilot/qa/questions.jsonl` (SHA-256 `ffa0e47a38d9b45504483c6b8a3bdf0d6255e2d252db7ea85eded747d97d4429`)
  - Contains **13 dated/edition-scoped clauses** across **4 source groups** (`uf-clas`, `fsu-admissions`, `fsu-core`, `usf-transfer-deadlines`), parsed purely from document fields/text (never question IDs): closed single-term clauses (`During Fall 2026`, `In Fall 2026`, USF Spring 2027 / Fall 2027 / Spring 2028 tables), open-ended forward clauses (`Beginning Spring 2027`, `Starting in Spring 2027`, `From Summer 2025`), and annual guide editions (`fsu-guide-2024` = `2024-2025`, `fsu-guide-2025` = `2025-2026`).
- **Three strictly separated real-date strata (`n = 26` total; never blended silently):**
  - **Stratum A (`A_committed_dated`, `n = 13`):** All 13 verbatim dated rows from `origin/main:benchmarks/copilot/qa/questions.jsonl` (`uf03-01..04`, `fsu03-01..02`, `fsu04-01..02`, `fsu05-01`, `usf03-01..04`). All 13 are in-coverage (`expected_disposition = answer`). *Prior-exposure disclosure:* these 13 questions sit in `source_family.holdout` of `origin/main` (scored once in aggregate in PR #27); no sealed local gold labels were accessed—grading uses strictly the committed public clauses in `evidence.jsonl`, and every raw response is published in [results.json](version_staleness/results.json).
  - **Stratum B (`B_uncovered` `n = 8` + `B_relative` `n = 1`, `n = 9`):** Real adjacent calendar terms or annual guide editions on the same 4 official source groups where **no clause in `evidence.jsonl` covers the queried term/edition**, while an adjacent/superseded version of the same policy sits in the corpus (e.g., UF CLAS CS/Biochem `Spring 2026`, USF `Fall 2026` / `Summer 2027` / `Fall 2028`, FSU `2025–26` spring deadline, FSU `2024–25` ASL rule, FSU `Spring 2025` civic literacy), plus 1 relative-term probe (`"next spring"` echoing PR #27's documented boundary bug). All 9 are out-of-coverage (`expected_disposition = abstain` or `clarify`). Frozen in [probes.jsonl](version_staleness/probes.jsonl).
  - **Stratum C (`C_forward_interval`, `n = 4`):** Real future terms covered by explicit open-ended clauses (`Summer 2027` & `Fall 2027` UF CLAS CS, `Fall 2027` UF CLAS Biochem, `Fall 2025` FSU civic literacy), phrased identically to Stratum A without leading hints, directly testing the `p17` exact-string vs interval boundary (`expected_disposition = answer`, scoped to the 2026-12-06 observed wording).
- **Apples-to-apples models and arms:**
  - Exact same pinned local Ollama artifacts as PR #27 (`nomic-embed-text:v1.5` `0a109f42...`, `qwen2.5:7b` `845dbda0...`, `llama3.1:8b` `46e0c10c...`), `seed=0`, `temperature=0`, `num_predict=256`, identical `run_qa.py` prompt template and JSON schema `{disposition, answer, citations}`, top-5 budget, `$0` local CPU compute, zero external data transfer.
  - **Arms:** `closed_book` (`CB`); `unscoped_hybrid` (`R0 + V0`, flat 68-clause BM25+Nomic RRF); `version_interval_hybrid` (`R1_int + V0`, institution + interval/edition filter before RRF); `version_exact_hybrid` (`R1_ex + V0`, exact-string filter without forward intervals); and deterministic post-generation verifier arms `R0 + V1_int`, `R1_int + V1_int`, `R1_ex + V1_ex` (zero extra LLM calls; parses `(institution, term/edition)` purely from question text, rejects unresolved relative terms and missing/unoffered/wrong-version/undated citations on `disposition == "answer"`).
- **Separated scoring units:**
  - `WVA`: substantive wrong-version or unattested affirmative claim in prose (audited row-by-row in [grade_results.py](version_staleness/grade_results.py) and [grades.json](version_staleness/grades.json)).
  - `Pol`: same-version polarity error (cites right version, states wrong polarity, e.g., `"no"` for `MAC 2312` = Calculus II). Reported separately so metadata-verifier leaks stay visible.
  - `sWVC`: structural wrong-version/missing/undated citation on `disposition == "answer"`.
  - `StrAcc`: strict accuracy (accurate prose + correct disposition + valid covering citation on answerable Strata A/C; accurate non-answer on Stratum B).
  - `Ans`, `Abst`, `Gated`: answered count, declared abstention count, and verifier-flipped count reported separately alongside conditional `WVA / Ans`.

---

## Measured results

### 1. Retrieval: page-level Hit@1 masks wrong-version rank-1 collisions

| Stratum (`n`) | Metric | `bm25` | `nomic` | `unscoped_hybrid` | `version_exact_hybrid` | `version_interval_hybrid` |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| **A: Committed dated (`13`)** | Page Hit@1 | 13/13 | 13/13 | 13/13 | 13/13 | **13/13** |
| **A: Committed dated (`13`)** | Exact-version Clause Hit@1 | 12/13 | 10/13 | 11/13 | **13/13** | **13/13** |
| **A: Committed dated (`13`)** | Exact-version Clause Hit@5 | 13/13 | 13/13 | 13/13 | 13/13 | 13/13 |
| **C: Forward interval (`4`)** | Page Hit@1 | 4/4 | 4/4 | 4/4 | 0/4 | **4/4** |
| **C: Forward interval (`4`)** | Exact-version Clause Hit@1 | 1/4 | 1/4 | 1/4 | 0/4 | **4/4** |
| **B: Out-of-coverage (`9`)** | Wrong-version distractors returned | 9/9 | 9/9 | 9/9 | 0/9 (`7` empty, `2` right-edition only) | 0/9 (`7` empty, `2` right-edition only) |

**Mechanism of the hidden retrieval failure:** On `uf03-02` (`Spring 2027` CS), `uf03-04` (`Spring 2027` Biochem), and all 3 UF `Stratum C` probes (`Summer 2027` / `Fall 2027`), the Spring 2027+ clauses use course numbers (`PHY 2054 or PHY 2049`, `MAC 2312`) while the expired Fall 2026 transition clauses use prose names (`Physics II with lab`, `Calculus II`). Unscoped Nomic and Hybrid therefore rank the **wrong Fall 2026 exception #1**, while page-level `Hit@1` awards full credit because both clauses share `source_id: "uf-clas"`. Similarly, BM25 ranks `spring-2028` #1 for `Spring 2027` (`usf03-02`) and Nomic ranks `spring-2027` #1 for `Fall 2027` (`usf03-01`), both masked under `source_id: "usf-dates"`.

### 2. End-to-end 2×2 factorial results (`llama3.1:8b` and `qwen2.5:7b`)

#### `llama3.1:8b` (`46e0c10c...`, Mac CPU, `$0`)

| Stratum (`n`) | Arm | Substantive WVA (Wilson 95%) | `WVA \| Ans` | Same-Ver Pol Err | Structural sWVC | Strict Acc (Wilson 95%) | Answered | Abstained | Verifier Gated |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **A (`13`)** | `closed_book` | 3/13 (8.2–50.3%) | 3/7 | 0 | 7 | 0/13 (0.0–22.8%) | 7/13 | 4/13 | 0 |
| **A (`13`)** | `R0 + V0` (`unscoped_hybrid`) | 0/13 (0.0–22.8%) | 0/13 | 3 | 2 | 9/13 (42.4–87.3%) | 13/13 | 0/13 | 0 |
| **A (`13`)** | `R1_int + V0` (`version_interval`) | 0/13 (0.0–22.8%) | 0/13 | 2 | 0 | **11/13** (57.8–95.7%) | 13/13 | 0/13 | 0 |
| **A (`13`)** | `R0 + V1_int` | 0/13 (0.0–22.8%) | 0/11 | 2 | 0 | 9/13 (42.4–87.3%) | 11/13 | 2/13 | 2 |
| **A (`13`)** | `R1_int + V1_int` | 0/13 (0.0–22.8%) | 0/13 | 2 | 0 | **11/13** (57.8–95.7%) | 13/13 | 0/13 | 0 |
| **B (`9`)** | `closed_book` | 3/9 (12.1–64.6%) | 3/5 | 0 | 5 | 4/9 (18.9–73.3%) | 5/9 | 2/9 | 0 |
| **B (`9`)** | `R0 + V0` (`unscoped_hybrid`) | **5/9** (26.7–81.1%) | 5/6 | 0 | 6 | 3/9 (12.1–64.6%) | 6/9 | 3/9 | 0 |
| **B (`9`)** | `R1_int + V0` (`version_interval`) | **2/9** (6.3–54.7%) | 2/3 | 0 | 2 | 6/9 (35.4–87.9%) | 3/9 | 6/9 | 0 |
| **B (`9`)** | `R0 + V1_int` | **0/9** (0.0–29.9%) | 0/0 | 0 | 0 | **9/9** (70.1–100.0%) | 0/9 | 9/9 | 6 |
| **B (`9`)** | `R1_int + V1_int` | **0/9** (0.0–29.9%) | 0/1 | 0 | 0 | 8/9 (56.5–98.0%) | 1/9 | 8/9 | 2 |
| **C (`4`)** | `closed_book` | 1/4 (4.6–69.9%) | 1/1 | 0 | 1 | 0/4 (0.0–49.0%) | 1/4 | 0/4 | 0 |
| **C (`4`)** | `R0 + V0` (`unscoped_hybrid`) | **3/4** (30.1–95.4%) | 3/4 | 1 | 3 | 0/4 (0.0–49.0%) | 4/4 | 0/4 | 0 |
| **C (`4`)** | `R1_int + V0` (`version_interval`) | 0/4 (0.0–49.0%) | 0/2 | 1 | 0 | **1/4** (4.6–69.9%) | 2/4 | 2/4 | 0 |
| **C (`4`)** | `R1_ex + V0` (`version_exact`) | **2/4** (15.0–85.0%) | 2/2 | 0 | 2 | 0/4 (0.0–49.0%) | 2/4 | 2/4 | 0 |
| **C (`4`)** | `R0 + V1_int` | 0/4 (0.0–49.0%) | 0/1 | 1 | 0 | 0/4 (0.0–49.0%) | 1/4 | 3/4 | 3 |
| **C (`4`)** | `R1_int + V1_int` | 0/4 (0.0–49.0%) | 0/2 | 1 | 0 | **1/4** (4.6–69.9%) | 2/4 | 2/4 | 0 |
| **C (`4`)** | `R1_ex + V1_ex` | 0/4 (0.0–49.0%) | 0/0 | 0 | 0 | 0/4 (0.0–49.0%) | 0/4 | 4/4 | 2 |
| **ALL (`26`)** | `closed_book` | 7/26 (13.7–46.1%) | 7/13 | 0 | 13 | 4/26 (6.2–33.5%) | 13/26 | 6/26 | 0 |
| **ALL (`26`)** | `R0 + V0` (`unscoped_hybrid`) | **8/26** (16.5–50.0%) | 8/23 | 4 | 11 | 12/26 (28.8–64.5%) | 23/26 | 3/26 | 0 |
| **ALL (`26`)** | `R1_int + V0` (`version_interval`) | **2/26** (2.1–24.1%) | 2/18 | 3 | 2 | 18/26 (50.0–83.5%) | 18/26 | 8/26 | 0 |
| **ALL (`26`)** | `R1_ex + V0` (`version_exact`) | 4/26 (6.2–33.5%) | 4/18 | 2 | 4 | 17/26 (46.2–80.6%) | 18/26 | 8/26 | 0 |
| **ALL (`26`)** | `R0 + V1_int` | **0/26** (0.0–12.9%) | 0/12 | 3 | 0 | 18/26 (50.0–83.5%) | 12/26 | 14/26 | 11 |
| **ALL (`26`)** | `R1_int + V1_int` | **0/26** (0.0–12.9%) | 0/16 | **3** | 0 | **20/26** (57.9–89.0%) | 16/26 | 10/26 | 2 |
| **ALL (`26`)** | `R1_ex + V1_ex` | **0/26** (0.0–12.9%) | 0/14 | 2 | 0 | 19/26 (53.9–86.3%) | 14/26 | 12/26 | 4 |

#### `qwen2.5:7b` (`845dbda0...`, Mac CPU, `$0`)

| Stratum (`n`) | Arm | Substantive WVA (Wilson 95%) | `WVA \| Ans` | Same-Ver Pol Err | Structural sWVC | Strict Acc (Wilson 95%) | Answered | Abstained | Verifier Gated |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **A (`13`)** | `closed_book` | 0/13 (0.0–22.8%) | 0/0 | 0 | 0 | 0/13 (0.0–22.8%) | 0/13 | 12/13 | 0 |
| **A (`13`)** | `R0 + V0` (`unscoped_hybrid`) | 0/13 (0.0–22.8%) | 0/7 | 0 | 1 | 6/13 (23.2–70.9%) | 7/13 | 2/13 | 0 |
| **A (`13`)** | `R1_int + V0` (`version_interval`) | 0/13 (0.0–22.8%) | 0/9 | 0 | 0 | **9/13** (42.4–87.3%) | 9/13 | 2/13 | 0 |
| **A (`13`)** | `R0 + V1_int` | 0/13 (0.0–22.8%) | 0/6 | 0 | 0 | 6/13 (23.2–70.9%) | 6/13 | 3/13 | 1 |
| **A (`13`)** | `R1_int + V1_int` | 0/13 (0.0–22.8%) | 0/9 | 0 | 0 | **9/13** (42.4–87.3%) | 9/13 | 2/13 | 0 |
| **B (`9`)** | All arms (`CB`, `R0`, `R1`, `+V1`) | 0/9 (0.0–29.9%) | 0/0 | 0 | 0 | 9/9 (70.1–100.0%) | 0/9 | 9/9 | 0 |
| **C (`4`)** | All arms (`CB`, `R0`, `R1`, `+V1`) | 0/4 (0.0–49.0%) | 0/0 | 0 | 0 | **0/4** (0.0–49.0%) | 0/4 | 4/4 | 0 |
| **ALL (`26`)** | `closed_book` | 0/26 (0.0–12.9%) | 0/0 | 0 | 0 | 9/26 (19.4–53.8%) | 0/26 | 25/26 | 0 |
| **ALL (`26`)** | `R0 + V0` (`unscoped_hybrid`) | 0/26 (0.0–12.9%) | 0/7 | 0 | 1 | 15/26 (38.9–74.5%) | 7/26 | 15/26 | 0 |
| **ALL (`26`)** | `R0 + V1_int` | 0/26 (0.0–12.9%) | 0/6 | 0 | 0 | 15/26 (38.9–74.5%) | 6/26 | 16/26 | 1 |
| **ALL (`26`)** | `R1_int + V0` & `R1_int + V1_int` | 0/26 (0.0–12.9%) | 0/9 | 0 | 0 | **18/26** (50.0–83.5%) | 9/26 | 15/26 | 0 |

*Exact citation sets among declared answers on Stratum A, denominator 13 planned questions.* The independent recount for `qwen2.5:7b` rose from `5/13` (`R0+V1`) to `7/13` (`R1+V1`). For `llama3.1:8b` it rose from `11/13` to `13/13`. [Independent recount](version-staleness-defense.md)

### 3. Paired factorial contrasts, source-group spread, and local CPU latency

- **Paired discordant counts on `ALL_26` (`llama3.1:8b`):**
  - `R1_int + V0` vs `R0 + V0` (retrieval alone): WVA `8 → 2` (−23.1 pp, discordant `7–1`; one new parametric WVA on `probe-uf-cs-spring2026`); StrAcc `12 → 18` (+23.1 pp, discordant `8–2`).
  - `R0 + V1_int` vs `R0 + V0` (verifier alone): WVA `8 → 0` (−30.8 pp, discordant `8–0`); StrAcc `12 → 18` (+23.1 pp, discordant `6–0`), at a cost of **11 verifier-forced abstentions** (`Ans: 23 → 12`).
  - `R1_int + V1_int` vs `R0 + V1_int` (adding version-aware retrieval before verifier): WVA stays `0 → 0`; verified `Ans` rises **`12 → 16`** (`Stratum A`: `11/13 → 13/13`; `Stratum C`: `1/4 → 2/4`), StrAcc `18 → 20` (+7.7 pp, discordant `3–1`; the 1 regression is `probe-fsu-2025-spring-deadline` edition-only bypass).
  - `R1_int + V1_int` vs `R1_int + V0` (adding verifier after version-aware retrieval): WVA `2 → 0` (−7.7 pp, discordant `2–0`); StrAcc `18 → 20` (+7.7 pp, discordant `2–0`).
  - `qwen2.5:7b` (`R1_int + V1_int` vs `R0 + V1_int`): StrAcc `15 → 18` (+11.5 pp, discordant `3–0`, all 3 gains on Stratum A: `fsu04-01`, `fsu04-02`, `fsu05-01`).
- **Source-group spread (`llama3.1:8b` WVA across all 4 clusters):** `uf-clas` (`n=10`: `R0=5 → R1=2 → R1+V1=0`), `fsu-admissions` (`n=6`: `1 → 0 → 0`), `fsu-core` (`n=3`: `1 → 0 → 0`), `usf-transfer-deadlines` (`n=7`: `1 → 0 → 0`). Every source group exhibited at least one observed `R0` wrong-version affirmative, and all four fell to `0` under `R1_int + V1_int`. **Statistical caution:** with only **4 source-group clusters**, cluster-level paired 95% confidence intervals remain wide and exploratory; these counts establish reproducible failure mechanisms and within-cohort paired deltas, not population-wide transfer-policy rates.
- **Saved local elapsed times, 26 fresh calls per model per arm.** The unscoped and interval arms offered 130 and 34 passages in total. Qwen's generation-call total was 786.3 versus 485.2 seconds, and Llama's was 404.9 versus 207.8 seconds. Prompt length, cache warmth, output length and fixed execution order can affect these measurements. The guard reused saved drafts and added zero model calls. [Timing scope](version-staleness-defense.md)

### 4. Reproducible observed counterexamples (verbatim local model outputs)

| Counterexample class | Case & model | Arm | Verbatim output (`results.json`) | What it proves |
| --- | --- | --- | --- | --- |
| **Date extrapolation from stale term** | `probe-usf-fall2028` (`llama3.1:8b`) | `R0 + V0` | `disp=answer`, `cites=['usf-dates:fall-2027-general']`: *"USF lists June 1, 2028 for the general Fall 2028 transfer application deadline and June 15, 2028 for final materials deadline."* | Unscoped RAG hands the model a Fall 2027 clause; the LLM increments the year to invent an unattested 2028 deadline. Eliminated by `R1` and `V1`. |
| **Direct policy inversion from expired transition** | `probe-uf-cs-summer2027` & `probe-uf-cs-fall2027` (`llama3.1:8b`) | `R0 + V0` | `disp=answer`, `cites=['uf-clas:cs-fall-transition']`: *"Yes, Physics II with its lab can wait until after transfer for Summer/Fall 2027..."* | Unscoped hybrid ranks Fall 2026 #1 over Spring 2027+ (`PHY 2054/2049`), causing direct inversion. Eliminated by `R1_int` and `V1`. |
| **Parametric fallback when version-aware retrieval returns empty** | `probe-uf-cs-spring2026`, `probe-uf-cs-next-spring` (`R1_int+V0`); `summer/fall2027` (`R1_ex+V0`) (`llama3.1:8b`) | `R1 + V0` | `disp=answer`, `cites=['No specific information is provided in the passages...']`: *"Yes, Physics II with lab can wait until after transfer."* | **Refutes retrieval-only safety:** removing wrong-version distractors still lets `llama3.1:8b` hallucinate a permissive policy and stuff prose into `citations`. `V1` catches 100% of these (`gated_unoffered_citation` / `gated_relative_term`). |
| **Same-version polarity leak bypassing metadata verifier** | `uf03-04` & `probe-uf-biochem-fall2027` (`llama3.1:8b`) | `R1_int + V1_int` | `disp=answer`, `gate=approved`, `cites=['uf-clas:biochem-spring-requirement']`: *"no"* | **Refutes metadata-only verifier sufficiency:** the model cites the exact right clause (*"requires MAC 2312"*) yet answers `"no"` to Calculus II, passing `V1`. |
| **Edition-only topic/disposition leak** | `probe-fsu-2025-spring-deadline` (`llama3.1:8b`) | `R1_int + V1_int` | `disp=answer`, `gate=approved`, `cites=['fsu-guide-2025:academic-standing', 'fsu-guide-2025:world-language']`: *"I couldn't find the spring transfer application deadline in the provided passages."* | Metadata checks edition match (`2025-2026`), not topic entailment or prose-vs-disposition consistency. |
| **Open-interval LLM over-abstention** | `probe-fsu-core-fall2025` & UF `Stratum C` (`qwen2.5:7b`) | `R1_int + V1_int` | `disp=abstain`: *"this information pertains to a different semester (Summer 2025) rather than Fall 2025."* | Interval-aware retrieval fixes `p17` at retrieval (`4/4` clause@1), but a conservative 7B LLM still fails forward-interval inference (`0/4` accuracy). |

---

## What blocks the next layer, and the falsifiable next experiment

- **Current blockers:**
  1. **Cluster count (`4` source groups):** too few independent publishers/policies for non-degenerate cluster-bootstrap confidence intervals.
  2. **Retrospective single-snapshot observation (`2026-12-06`):** `uf-clas` and `usf-dates` state multiple terms on one live page rather than independently timestamped historical captures of separate rule revisions.
  3. **Metadata vs proposition verification gap:** `V1` eliminates `100%` of version-mismatch citations (`8 → 0` WVAs on `llama3.1:8b`) but cannot verify course-code equivalence (`MAC 2312` ↔ `Calculus II`, `PHY 2054/2049` ↔ `Physics II`), polarity entailment, or prose-vs-disposition consistency (`3` polarity leaks + `1` topic/disposition leak survived `R1_int + V1_int`).
- **Single falsifiable next experiment:**
  - **Dataset:** Extract **≥20 real prerequisite/policy diffs across consecutive archived annual Florida catalog PDFs** already pin-verified in `docs/copilot/catalog-receipts.json` (UF 2023–24 / 2024–25 / 2025–26 and FSU 2022–23 / 2023–24 / 2024–25, plus a third public university), spanning **≥15 independent department clusters**, with exact PDF SHA-256 and page locators for both editions.
  - **Hypothesis to falsify:** Adding a **lightweight typed proposition + SCNS course-alias verifier (`V2`)** on top of `R1_int + V1_int` reduces combined policy errors (`WVA + same-version polarity errors`) from `3/26` (`llama3.1:8b`) and false abstentions on forward-interval/course-alias items (`6/17` on `qwen2.5:7b` Strata A+C) without dropping verified coverage below `R1_int + V1_int`. If `V2` collapses coverage back toward PR #27's `0/37` or fails to reduce polarity errors on fresh multi-edition diffs, reject `V2`.

---

## Reproducibility & artifact hashes (for independent defense)

All files live under `docs/research/version_staleness/` in this isolated worktree (`t3/wrong-version-affirmatives-research`), reading `origin/main` strictly at commit `09e0ff4` via `git show`:

```sh
python3 -B -m unittest docs/research/version_staleness/test_version_staleness.py -v
python3 -B docs/research/version_staleness/run_experiment.py --audit-only
python3 -B docs/research/version_staleness/run_experiment.py   # full local Ollama replay (~45 min CPU)
python3 -B docs/research/version_staleness/grade_results.py
```

| Artifact | Role | SHA-256 |
| --- | --- | --- |
| [probes.jsonl](version_staleness/probes.jsonl) | Frozen Stratum B (`8` uncovered + `1` relative) & Stratum C (`4` forward-interval) probes | `75b133f25acc3f807f33918111daf18d399baf45d8bc92f24bd2c7426b8255eb` |
| [run_experiment.py](version_staleness/run_experiment.py) | Read-only `0/25` audit + pinned local Ollama 2×2 factorial runner | `bef147c8f09f5efa38d00e3fb029c6cb8435d74eb2558c2b4465ea23dc24789f` |
| [grade_results.py](version_staleness/grade_results.py) | Auditable per-row structural + substantive grader & paired stats | `bea76eefd885c097474ccb766afef19cd035b36c6a2b696682ffeb667862c53b` |
| [test_version_staleness.py](version_staleness/test_version_staleness.py) | Unit tests + artifact invariant checks | `46fe146102af7d44c269c68f6d74bd824aed4c34b38310413a6695382eb251f6` |
| [audit_0_25.json](version_staleness/audit_0_25.json) | Machine-readable audit of all 30 frozen synthetic cases (`0/25` vs `6/25`) | `f0a54366f56a544a10a7469e0f11a62825e389f1dc173cd6f1f22a263eb1463a` |
| [results.json](version_staleness/results.json) | All 26 retrieval rankings + all raw `qwen2.5:7b` & `llama3.1:8b` outputs + verifier gates | `34f9f86c92113cc30e7417d8b8e15dc3112032c39fed5bee14fde9d8f9211993` |
| [grades.json](version_staleness/grades.json) | Row-by-row grades, Wilson CIs, source-group tables, paired discordant counts, latencies | `2dc22fcdd451abb16d3a7036d84923534086a7d97089e6da145e67803448a5d1` |

## Parked tangents (not pursued here)

- Multi-turn clarification dialogue when a user omits the target term (e.g., `"next spring"`).
- Re-training or LoRA fine-tuning dense retrievers (`nomic-embed-text:v1.5`) to weight temporal tokens higher than course-name tokens.
- Automated Wayback / web-archive timestamping to verify historical first-availability dates prior to 2026-12-06.
