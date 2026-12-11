# Florida Typed Policy 8-Case Frozen Holdout Outcome (2026-12-06)

**Scope & label:** This report scores the **8-case frozen holdout** (`FL-TH-01`–`FL-TH-08`, synthetic student records evaluated against public Florida policy snapshots) produced by the pinned typed policy evaluator (`36b0e93e`) and frozen deterministic adapter (`29c712e`). It is **not** real-applicant validation, advisor sign-off, or a broad accuracy estimate. The earlier 11-case comparison (`docs/typed-policy-dev-comparison-2026-12-06.json`, 2/11 answered, 2/2 joint exact, 2/2 strict abstains) is **DEVELOPMENT** only (facts, gold, and rules written with labels visible).

## Headline outcome (Primary Gold)

**The pinned evaluator produced zero decided answers (`0/8` overall, `0/5` engine-executed, `0/3` determinate gold, `0/2` eligible determinate gold, `0/1` positive gold).**

- **Execution partition (`N = 8`):**
  - `answered`: **0/8**
  - `engine_abstain`: **4/8** (`FL-TH-02` `INSUFFICIENT_EVIDENCE`, `FL-TH-03` `TEMPORAL_LIMIT`, `FL-TH-04` `TEMPORAL_LIMIT`, `FL-TH-05` `UNKNOWN_VERSION`)
  - `engine_unsupported`: **1/8** (`FL-TH-07` `UNSUPPORTED_INPUT`)
  - `adapter_error`: **3/8** (`FL-TH-01`, `FL-TH-06`, `FL-TH-08` — `FactRecord` rejected `observation_date: 2026-12-06 > evaluation_date`; `evaluate()` never ran, `raw_output: null`)
- **Comparable decided-claim metrics (`A = 0`, `A_d = 0`):**
  - Status accuracy on comparable decided claims: **0/0 (`null`)**
  - Exact controlling citations on comparable decided claims: **0/0 (`null`)**
  - Joint exact (status + exact controlling citations) on comparable decided claims: **0/0 (`null`)** (of determinate gold: **0/3**)
  - Answered risk: **0/0 (`null`)**
- **Expected abstention (`U_abstain = 4` primary: `FL-TH-01`, `FL-TH-05`, `FL-TH-06`, `FL-TH-08`):**
  - Strict expected abstention: **1/4** (`FL-TH-05` only; `UNKNOWN_VERSION` matches `policy_version_for_entry_term_not_observed`)
  - Family expected abstention: **1/4** (`FL-TH-05` only)
  - Adapter errors (`FL-TH-01`, `FL-TH-06`, `FL-TH-08`) are **not** counted as engine abstentions because the engine never executed.
- **Expected unsupported (`U_unsupported = 1`: `FL-TH-04`):**
  - Strict match: **0/1**. Gold marks `FL-TH-04` as `unsupported` (`major_level_guarantee_question_on_institutional_route`) and explicitly lists `"abstain-for-missing-evidence used in place of unsupported"` as a wrong answer. The engine returned `TEMPORAL_LIMIT` as its primary output and placed `NOT_IN_SCOPE_OF_ROUTE` only inside the unscored `observation_sensitivity` block (`scored: false`).
- **Unsafe YES:** **0** paired with **`0/0` answered predictions** (`0/7` non-positive gold, `0/8` all cases). Zero unsafe YES with zero answered predictions is trivial non-answering, not demonstrated precision on positive claims.
- **Controlling clause misses:**
  - *Primary definition (on comparable decided claims `A_d = 0`):* **0 misses across 0 comparable decided claims (`null` rate)** — cannot be read as 0% citation error because no determinate claim was answered.
  - *Diagnostic (across determinate gold `D = 3`):* **11 un-cited gold controlling clauses** across `FL-TH-02` (3), `FL-TH-03` (4), and `FL-TH-07` (4) because `cited_clause_ids` was `[]` on every executed case.

## All eight metric denominators

| # | Denominator | Primary Gold | TH-02 Sensitivity (unpromoted) | Cases |
|---|---|---:|---:|---|
| 1 | All holdout cases (`N`) | 8 | 8 | `FL-TH-01`–`FL-TH-08` |
| 2 | Engine-executed cases (`E`, excluding `adapter_error`) | 5 | 5 | `FL-TH-02`, `FL-TH-03`, `FL-TH-04`, `FL-TH-05`, `FL-TH-07` |
| 3 | Determinate gold cases (`D`: `met`, `not_met`, `conditional`) | 3 | 2 | Primary: `FL-TH-02`, `FL-TH-03`, `FL-TH-07`; Sens: `FL-TH-03`, `FL-TH-07` |
| 4 | Eligible determinate gold (`D_elig = D - unsupported_on_D`) | 2 | 1 | Primary: `FL-TH-02`, `FL-TH-03`; Sens: `FL-TH-03` |
| 5 | Expected-abstain gold (`U_abstain`) | 4 | 5 | Primary: `FL-TH-01`, `FL-TH-05`, `FL-TH-06`, `FL-TH-08`; Sens: +`FL-TH-02` |
| 6 | Expected-unsupported gold (`U_unsupported`) | 1 | 1 | `FL-TH-04` |
| 7 | Answered / comparable decided claims (`A` / `A_d`) | 0 / 0 | 0 / 0 | none |
| 8 | Positive gold (`P`) / non-positive gold (`N - P`) | 1 / 7 | 1 / 7 | `P`: `FL-TH-07`; `N - P`: all others |

## Case-level ledger

| Case | Pathway / Cutoff | Gold (Primary) | Execution Bucket | Engine Status / Reason | Scoring Disposition (Primary) |
|---|---|---|---|---|---|
| `FL-TH-01` | `irsc->ucf` / `2025-09-25` | `abstain` (`route_effective_status_unverified_at_evidence_cutoff`) | `adapter_error` | `null` (`observation_date > evaluation_date`) | Adapter failure before `evaluate()`; NOT counted as abstain |
| `FL-TH-02` | `irsc->ucf` / `2026-12-06` | `not_met` (`route_not_in_effect_at_application_event`) | `engine_abstain` | `ABSTAIN` / `INSUFFICIENT_EVIDENCE` (`ACTIVATION_DATE_UNKNOWN`) | `incorrect_abstain` (primary); strict+family abstain in unpromoted sensitivity |
| `FL-TH-03` | `irsc->ucf` / `2026-12-06` | `conditional` (A.A. expected `2027-05-06`) | `engine_abstain` | `ABSTAIN` / `TEMPORAL_LIMIT` (`NO_SCOPED_CLAIM_FOR_TARGET_TERM`) | `incorrect_abstain` (no `CONDITIONAL` status; FAQ clauses absent) |
| `FL-TH-04` | `irsc->ucf` / `2026-12-06` | `unsupported` (`major_level_guarantee_question_on_institutional_route`) | `engine_abstain` | `ABSTAIN` / `TEMPORAL_LIMIT` (unscored sensitivity: `NOT_IN_SCOPE_OF_ROUTE`) | Miss on `U_unsupported` (0/1); abstained on target-term limit instead of unsupported shape |
| `FL-TH-05` | `uf-clas-cs` / `2026-12-06` | `abstain` (`policy_version_for_entry_term_not_observed`) | `engine_abstain` | `ABSTAIN` / `UNKNOWN_VERSION` (`BEFORE_SPRING_2027`) | **Match** (strict + family expected abstain: 1/4) |
| `FL-TH-06` | `uf-clas-cs` / `2026-10-15` | `abstain` (`source_not_shown_available_by_evidence_cutoff`) | `adapter_error` | `null` (`observation_date > evaluation_date`) | Adapter failure before `evaluate()`; NOT counted as abstain |
| `FL-TH-07` | `uf-clas-cs` / `2026-12-06` | `met` (positive) | `engine_unsupported` | `ABSTAIN` / `UNSUPPORTED_INPUT` (`question:MINIMUM_CRITERIA`, 13 unmodeled fields) | Miss (`unsupported_on_determinate`, 0/1 positive coverage) |
| `FL-TH-08` | `uf-clas-cs` / `2026-03-01` | `abstain` (`source_not_shown_available_by_evidence_cutoff`) | `adapter_error` | `null` (`observation_date > evaluation_date`) | Adapter failure before `evaluate()`; NOT counted as abstain |

## Pre-prediction FL-TH-02 dispute (unpromoted sensitivity)

Before predictions were scored, the coordinator disputed `FL-TH-02`'s frozen negative (`not_met`) because UCF Today records only the season (`"In Fall 2025, Indian River State College became the seventh partner"`) without an exact start date, and no source documents how UCF handled applications submitted on `2025-08-25` pending at the `2025-09-29` launch (gold's own `source_conflicts_or_unknowns` notes this residual risk).

- **Primary score keeps frozen gold (`not_met`)** and does **not** promote the sensitivity result.
- **Concrete unpromoted sensitivity** (reclassifying `FL-TH-02` as expected `abstain` for `activation_date_inside_partner_term_undocumented`): `D` changes from `3` to `2`, `D_elig` from `2` to `1`, `U_abstain` from `4` to `5`, `incorrect_abstain` from `2` to `1`, and strict/family expected abstention from **1/4** to **2/5** (`FL-TH-02`, `FL-TH-05`). Answered coverage remains **0/8** (`0/2` determinate, `0/1` positive), comparable decided accuracy remains **`null` (`0/0`)**, and adapter errors remain **3/8**.

## FL-TH-07 scope mapping (why missing answer is a miss without retuning)

`FL-TH-07` asks `major_prerequisite_check` for UF residential CLAS CS with completed MAC2311/2312/2313, PHY2053+L, PHY2049+L (mixed physics tracks), A.A. awarded `2026-08-06`, overall GPA `3.55`, and prerequisite GPA `3.48`. The frozen adapter (`scripts/run_typed_holdout.py:37, 52-54`) faithfully mapped this broad check to `Question.MINIMUM_CRITERIA` rather than narrowing it to `SELECTED_PHYSICS_II_LAB`. In `typed_policy.py:479-487`, missing Physics II produces `NOT_MET` under `MINIMUM_CRITERIA`, but complete Physics II only produces `MET` under `SELECTED_PHYSICS_II_LAB` and falls through to `UNSUPPORTED_INPUT` under `MINIMUM_CRITERIA` because Calculus I–III, Physics I+L, mixed-track handling, and GPA clauses are unmodeled. Narrowing the adapter post-hoc to `SELECTED_PHYSICS_II_LAB` would silently change the asked question and invalidate the frozen holdout; `FL-TH-07` is a genuine positive coverage miss (`0/1`).

## Provenance, commit ordering & reproducibility receipts

- **Commit ordering verified:**
  - `b96bd2063f09144ca5944fbffea39982af352275` (`2026-12-06 02:31:09 -0500`): Fact packet committed.
  - `0f5877aef42004077a01118a7f2596095970790b` (`2026-12-06 02:36:23 -0500`): Independent gold labels frozen on separate branch (not in ancestry of prediction commit).
  - `36b0e93e78d33787f131158659f68b8f29bb7cbf` (`2026-12-06 02:47:26 -0500`): Pinned typed evaluator and clause registry (direct parent of prediction commit).
  - `29c712e5e4f420f0c911a41cbce6818850edb40a` (`2026-12-06 02:53:01 -0500`): Blind typed holdout predictions frozen.
- **Verified unchanged SHA-256 digests:**
  - Fact packet (`docs/florida-typed-holdout-facts-2026-12-06.json`): `45d66c05f919217e5df2e1cd24657eb0b527d9219ae8c172ca300d0db719e823`
  - Predictions (`docs/florida-typed-holdout-predictions-2026-12-06.json`): `3e041bc783283543fe55f5293da06f69f2d88cfcdbb7d064fd3aa14c3f384922`
  - Frozen adapter (`scripts/run_typed_holdout.py`): `06632e1559f72afcb52a6bd364c50e80f29b9402a2c1bc7287ecebda76e1ce38`
  - Copied gold labels (`docs/florida-typed-holdout-labels-2026-12-06.json`, byte-identical to `0f5877ae` blob): `b5cc4d820d3b842cb0a895a90bf0a18fec5bba8c453357eb52925ebebd746a84`
- **Byte-for-byte reproductions (isolated checkout at `29c712e5`):**
  - `python3 -B scripts/run_typed_holdout.py --evaluate | cmp docs/florida-typed-holdout-predictions-2026-12-06.json -` → exit 0 (exact match).
  - `python3 -B scripts/typed_policy_compare.py | shasum -a 256` → `00fe8defdf3664fed5b05f007b6d3804393af3c84f9d06926765678a9842c757` (matches committed DEVELOPMENT comparison).
  - `python3 -B scripts/florida_blind_results.py | shasum -a 256` → `7b70d91f63c64b8d90c4bec182a79a16793b8e9c718420f1285d65635203fe2e`.
  - `python3 -B evaluation.py | shasum -a 256` → `efa67a7767b0757478f4bf1afd9d5d826c323e9e43d9249fa34be6e469ebce24`.
  - `python3 -B scripts/score_typed_holdout.py | cmp docs/florida-typed-holdout-score-2026-12-06.json -` → exit 0 (exact match; score JSON SHA-256 `f366d114fb6bb4c4432bf50664d82d9fc972d069051f7b0cd17fb6620a7082a5`).

## Specific blockers & next physical acceptance check

1. **`FactRecord` historical-cutoff crash (3/8 cases):** `FactRecord.__post_init__` rejects `observation_date > evaluation_date`, causing `FL-TH-01`, `FL-TH-06`, and `FL-TH-08` to fail at construction before `evaluate()` can invoke per-clause `_visibility(clause, evaluation_date)`.
2. **Zero positive/determinate coverage (0/3 determinate, 0/1 positive):** UF CLAS `MINIMUM_CRITERIA` lacks Calculus I–III, Physics I+L, mixed-track equivalence, GPA, and holistic no-guarantee clauses (`FL-TH-07`); IRSC->UCF lacks `CONDITIONAL` status and UCF DirectConnect FAQ clauses (`FL-TH-03`).
3. **Structural unsupported vs. temporal-limit ordering (`FL-TH-04`):** `LIMITED_ACCESS_ADMISSION` checks `question_as_of == TARGET_TERM` first and abstains with `TEMPORAL_LIMIT` rather than flagging the unsupported major-level guarantee shape on the primary output.
4. **Registry/engine hygiene:** `FL-TH-02` duplicates `UCF-DC-LAUNCH-FALL2025` in `context_clause_ids` (`typed_policy.py:602`); clause IDs diverge between pinned registry and independent labeler; Dec 6 HTML hash drift left `source_snapshot_ids` empty on UF cases.

**Next physical acceptance check:** Decouple query `evaluation_date` / `evidence_cutoff_date` from registry `source_observed_date` so historical-cutoff queries execute `_visibility()` without constructor crashes; model the full UF CLAS CS prerequisite set (for `MINIMUM_CRITERIA` positives) and primary-output structural unsupported handling for limited-access major guarantees; then freeze a **new, disjoint** holdout packet (these 8 cases are now opened and cannot be reused as a blind holdout).
