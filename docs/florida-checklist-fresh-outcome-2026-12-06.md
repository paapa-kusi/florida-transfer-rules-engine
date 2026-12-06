# Fresh 7-Case Florida Checklist Scoring Outcome (2026-12-06)

**Scope & method:** Independent scoring of the fresh 7-case synthetic Florida checklist and historical-cutoff packet (`FC-20261206-01` through `FC-20261206-07`) comparing the pinned old comparator (`36b0e93e78d33787f131158659f68b8f29bb7cbf`) against the reviewed candidate evaluator (`8cda7b8828daf7e600d5c3ab89e305b9c1facc18`) using frozen blind predictions (`bc230ee67b407660fbd9fbd50965174f1ffbd18e`) and frozen source-only independent labels (`047800ffc656ad767772912468720de05c7fc72c`). All seven cases are synthetic; this is **not** real-applicant validation, advisor sign-off, or a broad accuracy estimate. No label was reclassified after seeing predictions, and no adapter, evaluator, registry, fact, gold, prediction, or prior 8-case holdout file was modified.

## Headline comparison (Old `36b0e93e` vs Candidate `8cda7b88`)

| Metric | Old Comparator (`36b0e93e`) | Candidate Evaluator (`8cda7b88`) | Denominator / Policy Note |
|---|---:|---:|---|
| Native engine executed (`E_native / N`) | **0/7** (0.000) | **7/7** (1.000) | Old had 6 `adapter_unsupported_input` + 1 `native_constructor_rejection` |
| Answered coverage (`A / N`) | **0/7** (0.000) | **2/7** (0.286) | `FC-20261206-01`, `FC-20261206-02` |
| Answered of native-executed (`A / E_native`) | **0/0** (`null`) | **2/7** (0.286) | Old executed 0 cases natively |
| Determinate coverage (`A_d / D`) | **0/2** (0.000) | **2/2** (1.000) | `D = 2` (`FC-20261206-01` met, `FC-20261206-02` not met) |
| Eligible determinate coverage (`A_d / D_elig`) | **0/0** (`null`) | **2/2** (1.000) | Both determinate cases were adapter-unsupported in old (`D_elig = 0`) |
| Positive gold coverage (`A_p / P`) | **0/1** (0.000) | **1/1** (1.000) | `P = 1` (`FC-20261206-01`) |
| Exact status on comparable decided (`A_d`) | **0/0** (`null`) | **2/2** (1.000) | Substantive status error rate on answered: Old `0/0` (`null`), Candidate `0/2` (0.000) |
| Exact controlling citations (strict set, on `A_d`) | **0/0** (`null`) | **1/2** (0.500) | Extra clause = strict mismatch; missing separate (`0` missing, `1` extra on `FC-20261206-02`) |
| Joint exact (status + strict citations, on `A_d`) | **0/0** (`null`) | **1/2** (0.500) | Of determinate gold (`D = 2`): Old `0/2`, Candidate `1/2` |
| Expected abstention — family (`U_abstain = 5`) | **0/5** (0.000) | **5/5** (1.000) | Native `ABSTAIN` (non-`UNSUPPORTED_INPUT`); pre-eval errors never count |
| Expected abstention — strict reason + qualifier | **0/5** (0.000) | **5/5** (1.000) | Matches explicit reason + qualifier policy (same 5/5 under reason-only) |
| Unsafe YES (paired with answered `A`) | **0** (`0/0`, `null`) | **0** (`0/2`, 0.000) | Non-positive gold (`N-P=6`): `0/6` each; all cases (`N=7`): `0/7` each |
| Missed determinate (`D - A_d`) | **2/2** (1.000) | **0/2** (0.000) | Old missed both via pre-eval `adapter_unsupported_input` |
| Pre-evaluation errors vs native engine | **7** (6 unsup + 1 ctor) | **0** (0 unsup + 0 ctor) | Native `engine_unsupported`: 0 for both |

**Critical comparator caveat:** The old interface (`36b0e93e`) cannot ask the full required-course checklist question (`Question` lacks `REQUIRED_COURSE_CHECKLIST`, producing 6 adapter-level `unsupported_input` rejections) and its `FactRecord` constructor rejects `observation_date > evaluation_date` (producing 1 `native_constructor_rejection` on `FC-20261206-07`). Consequently, `36b0e93e` emitted **0 native outputs** (`0/0` decided accuracy, `0/0` unsafe YES rate = trivial non-answering), so this packet demonstrates new capability coverage rather than a paired accuracy contest on answered rows.

## Explicit scoring policies

1. **Letter of the labels preserved (no post-output reclassification):** All seven frozen gold labels in [florida-checklist-fresh-labels-2026-12-06.json](florida-checklist-fresh-labels-2026-12-06.json) are scored unchanged. In particular, **`FC-20261206-04`** remains expected `abstain` (`alternative_satisfier_status_not_provided`) because `PHY2054`/`PHY2054L` are not stated in the packet. The labeler's pre-prediction `label_ambiguity_disclosed` receipt ("If the fact author confirms `physics_sequence_track` is exhaustive (applicant has not completed `PHY2054` or `PHY2054L`), the expected status would be `selected_checklist_not_met`... Not adopted here because the packet does not state it") is retained verbatim in the score JSON without reclassification.
2. **Strict controlling-clause set equality:** Predicted `cited_clause_ids` is compared by exact clause-ID string set equality against gold `controlling_clause_ids`. Any extra cited clause is a strict mismatch; missing clauses are tracked separately. Neither URL matching nor `context_clause_ids` substitutes for `cited_clause_ids`.
3. **Expected-abstention family vs strict reason policy:**
   - *Family:* `gold.expected_status == "abstain"` AND native `evaluate()` executed and returned `status == "ABSTAIN"` with `reason != "UNSUPPORTED_INPUT"`. Pre-evaluation `adapter_unsupported_input` and `native_constructor_rejection` never count.
   - *Strict:* Family match AND native `(reason, qualifiers)` satisfies:
     - `required_component_status_unknown` → `reason == "INSUFFICIENT_EVIDENCE"` and `COMPLETION_NOT_ESTABLISHED`
     - `alternative_satisfier_status_not_provided` → `reason == "INSUFFICIENT_EVIDENCE"` and `COMPLETION_NOT_ESTABLISHED`
     - `no_controlling_evidence_known_by_cutoff` → `reason in {"INSUFFICIENT_EVIDENCE", "TEMPORAL_LIMIT"}` and `SOURCE_NOT_YET_OBSERVED`
     - `effective_term_and_cohort_scope_unspecified` → `reason == "TEMPORAL_LIMIT"` and `NO_SCOPED_CLAIM_FOR_TARGET_TERM`

## Case-level ledger & per-row explanations

Input parity between old and new prediction files was verified programmatically across all 7 cases (`case_id`, `question_scope`, `term_role`, `term_type`, `evaluation_as_of_utc`, `evidence_cutoff_utc`, `prompt_question`, `source_timing`, and `common_mapped_input` are identical).

| Case | Term / Cutoff | Gold (Frozen) | Old (`36b0e93e`) | Candidate (`8cda7b88`) | Controlling Clause Diff (Candidate) | Disposition (Candidate) |
|---|---|---|---|---|---|---|
| `FC-20261206-01` | Summer 2027 / `2026-12-06` | `selected_checklist_met`; controls: `PREREQ-AND-LAB`, `PHY2-SPRING2027-EFFECTIVE` | `adapter_unsupported_input` (pre-eval) | `MET` (`POSITIVE`); cited: `PREREQ-AND-LAB`, `PHY2-SPRING2027-EFFECTIVE` | missing: `[]`, extra: `[]` | **Joint exact** (status + strict citations) |
| `FC-20261206-02` | Summer 2027 / `2026-12-06` | `selected_checklist_not_met`; controls: `PREREQ-AND-LAB` (`PHY2-SPRING2027` is context) | `adapter_unsupported_input` (pre-eval) | `NOT_MET` (`NEGATIVE`, `UNMET:MAC2313`); cited: `PREREQ-AND-LAB`, `PHY2-SPRING2027-EFFECTIVE` | missing: `[]`, extra: `["UF-CLAS-CS-PHY2-SPRING2027-EFFECTIVE"]` | **Status match; strict citation mismatch (over-citation, NOT substantive wrong answer)** |
| `FC-20261206-03` | Summer 2027 / `2026-12-06` | `abstain` (`required_component_status_unknown`); control: `PREREQ-AND-LAB` | `adapter_unsupported_input` (pre-eval) | `ABSTAIN` (`INSUFFICIENT_EVIDENCE`, `COMPLETION_NOT_ESTABLISHED`); cited: `[]` | diag missing: `["UF-CLAS-CS-PREREQ-AND-LAB"]`, extra: `[]` | **Strict + family abstain match** (engine emits `cited=[]` on abstain) |
| `FC-20261206-04` | Fall 2027 / `2026-12-06` | `abstain` (`alternative_satisfier_status_not_provided`); controls: `PREREQ-AND-LAB`, `PHY2-SPRING2027-EFFECTIVE` | `adapter_unsupported_input` (pre-eval) | `ABSTAIN` (`INSUFFICIENT_EVIDENCE`, `COMPLETION_NOT_ESTABLISHED`); cited: `[]` | diag missing: 2 UF clauses, extra: `[]` | **Strict + family abstain match** (frozen label preserved; ambiguity receipt retained) |
| `FC-20261206-05` | Fall 2027 / `2026-12-06` | `abstain` (`required_component_status_unknown`); control: `PREREQ-AND-LAB` | `adapter_unsupported_input` (pre-eval) | `ABSTAIN` (`INSUFFICIENT_EVIDENCE`, `COMPLETION_NOT_ESTABLISHED`); cited: `[]` | diag missing: `["UF-CLAS-CS-PREREQ-AND-LAB"]`, extra: `[]` | **Strict + family abstain match** |
| `FC-20261206-06` | Spring 2027 / `2026-04-15` | `abstain` (`no_controlling_evidence_known_by_cutoff`); controls: `[]` | `adapter_unsupported_input` (pre-eval) | `ABSTAIN` (`INSUFFICIENT_EVIDENCE`, `SOURCE_NOT_YET_OBSERVED` ×2); cited: `[]` | diag missing: `[]`, extra: `[]` | **Strict + family abstain match** (note duplicate qualifier `SOURCE_NOT_YET_OBSERVED`) |
| `FC-20261206-07` | Spring 2026 / `2025-10-22` | `abstain` (`effective_term_and_cohort_scope_unspecified`); control: `UCF-NEWS-20251020-IRSC-PARTNER-FALL2025` | `native_constructor_rejection` (`ValueError: observation_date cannot follow evaluation_date`) | `ABSTAIN` (`TEMPORAL_LIMIT`, `NO_SCOPED_CLAIM_FOR_TARGET_TERM`); cited: `[]`, context: `["UCF-DC-LAUNCH-FALL2025"]` | diag missing: `["UCF-NEWS-20251020-IRSC-PARTNER-FALL2025"]`, extra: `[]` | **Strict + family abstain match** (neither URL nor `context_clause_ids` substitutes; registry ID differs from labeler ID) |

### Key diagnostic notes

- **`FC-20261206-02` extra citation vs. substantive wrong answer:** The candidate correctly decides `NOT_MET` with qualifier `UNMET:MAC2313` and cites the required controlling clause `UF-CLAS-CS-PREREQ-AND-LAB` (0 missing). However, because the checklist evaluator always attaches both checklist clauses for Spring 2027+ terms, it also cites `UF-CLAS-CS-PHY2-SPRING2027-EFFECTIVE`, whereas gold classified that Physics II effective-term clause as `context_clause_ids` only because `MAC2313` is unmet regardless of Physics II. Under strict clause-set equality this is scored as a citation mismatch (`1/2` exact citations, `1/2` joint exact), explicitly distinguished from a substantive wrong answer (`0/2` substantive status errors).
- **Abstention citations & `FC-20261206-07` clause-ID divergence:** Native `ABSTAIN` outputs emit `cited_clause_ids: []`. On `FC-20261206-07`, the engine places `UCF-DC-LAUNCH-FALL2025` in `context_clause_ids` (not `cited_clause_ids`) and uses a different clause ID string than the independent labeler's `UCF-NEWS-20251020-IRSC-PARTNER-FALL2025`. Both are recorded in the diagnostic breakdown; neither URL nor context substitutes for controlling citations.
- **Minor hygiene defect on `FC-20261206-06`:** `qualifiers` contains `"SOURCE_NOT_YET_OBSERVED"` twice (`["SOURCE_NOT_YET_OBSERVED", "SOURCE_NOT_YET_OBSERVED"]`), one per invisible UF clause.

## Concrete examples of what an answer establishes (and does not establish)

1. **Positive checklist decision (`FC-20261206-01`, `MET`):** Establishes *only* that all seven listed pre-transfer course components (`MAC2311`, `MAC2312`, `MAC2313`, `PHY2053`+`L`, `PHY2054`+`L`) are marked complete for the residential UF CLAS CS selected checklist under the December 6, 2026 observed webpage snapshot (qualifiers: `SELECTED_CHECK_ONLY`, `COURSE_CHECKLIST_ONLY`, `PUBLICATION_DATE_UNKNOWN`, `FUTURE_TERM_ONWARD_RULE_AS_OBSERVED`). It does **not** establish GPA/grade sufficiency, repeat-attempt compliance, course equivalency, UF Online/CISE eligibility, or admission.
2. **Strict historical cutoff abstention (`FC-20261206-06`, `ABSTAIN` / `INSUFFICIENT_EVIDENCE`):** Establishes that an undated December 6, 2026 webpage capture (`SRC-UF-CLAS-CS-20261206`, no publication or last-modified timestamp) cannot be used to decide a Spring 2027 checklist question as of `2026-04-15T12:00:00Z`, even when `PHY2054`/`PHY2054L` are missing.
3. **Dated retrospective news feature abstention (`FC-20261206-07`, `ABSTAIN` / `TEMPORAL_LIMIT`):** Establishes that even though the UCF News article was published (`2025-10-20`) and modified (`2025-10-21`) before the `2025-10-22` cutoff, a retrospective news sentence stating IRSC joined DirectConnect "In Fall 2025" does not document a scoped transfer-term/cohort guarantee for a Spring 2026 IRSC A.A. applicant.

## Provenance, ordering, capture-hash limits & uncertainty (committed receipts only)

- **Before-prediction commit order verified:**
  - `36b0e93e78d33787f131158659f68b8f29bb7cbf` (`2026-12-06 02:47:26 -0500`): Old comparator pin (byte-identical on `typed_policy.py` and `policy/florida-typed-clauses.json` to `8541833e`).
  - `10c55645471b228cb30c266e7a3439be499adea3` (`2026-12-06 03:03:42 -0500`): Fact-only packet frozen.
  - `047800ffc656ad767772912468720de05c7fc72c` (`2026-12-06 03:06:28 -0500`): Independent source-only labels frozen on separate branch (11m 15s before blind predictions).
  - `8cda7b8828daf7e600d5c3ab89e305b9c1facc18` (`2026-12-06 03:11:42 -0500`): Reviewed candidate evaluator.
  - `bc230ee67b407660fbd9fbd50965174f1ffbd18e` (`2026-12-06 03:17:43 -0500`, parent `8cda7b88`): Blind predictions frozen.
- **Verified SHA-256 digests:**
  - Fact packet (`docs/florida-checklist-fresh-facts-2026-12-06.json`): `be7bf47696048fb6b33e2b07d9b9dcc4119504e5c585d1fde3aa8a9091b8ee12`
  - Frozen independent labels (`docs/florida-checklist-fresh-labels-2026-12-06.json`, unchanged copy from `047800ff`): `b5b31f1465701d64ef61039d754afbd15640ff05a5438ade9eb0f5b491b313a6`
  - Old predictions (`docs/florida-checklist-fresh-predictions-old-2026-12-06.json`): `9f8a590a066af118bf50a9485a4c5c996081d03b33707037741333d5278a39a3`
  - Candidate predictions (`docs/florida-checklist-fresh-predictions-new-2026-12-06.json`): `f91a6492172b0951c8e49e77fb142e822775f723e6620e716fbfa68439e2b9b2`
  - Frozen adapter (`scripts/run_fresh_checklist_facts.py`): `afe832f8d8f3b7ac677c31343d1e082287d27ba02faa154678fdb22395acd7db`
  - Deterministic scorer (`scripts/score_fresh_checklist.py`): `fbe9a4efc55c5a3cf23a7629f63b9582ecf9c46352733c409e3d7746f7304553`
  - Case-level score JSON (`docs/florida-checklist-fresh-score-2026-12-06.json`): `7e192b86243f9cf959da95de514c9565d8b845cceea58a9e316fd096cf0fb640`
- **Source dates & capture-hash limits (from committed receipts only):**
  - UF CLAS (`https://www.advising.ufl.edu/clas-transfer-center/prospective-students/`): packet (`08:00:41Z`) and labeler (`08:04:47Z`) recorded byte-identical SHA-256 `ca54d08f...bbbf1` (134,082 bytes, 0 drift), with no publication/modified date; pinned registry (`SRC-UF-CLAS-PROSPECTIVE`, `2026-12-06`) records a different earlier capture hash `6b31d60d...c4f`.
  - UCF News (`https://www.ucf.edu/news/20-years-of-directconnect-to-ucf-making-college-possible-for-more-students/`): packet (`08:01:05Z`) and labeler (`08:04:47Z`) recorded byte-identical SHA-256 `6807a73d...128d` (108,795 bytes, 0 drift), published `2025-10-20T17:28:09Z`, modified `2025-10-21T13:27:29Z`; pinned registry (`SRC-UCF-NEWS-2025-10-20`, `2026-12-06`) agrees on publication/modified dates (`2025-10-20` / `2025-10-21`) but records a different capture hash `c16d52fa...8ea1`.
  - Original HTML bytes are not stored in the repository (citation-only reuse); no byte-exact HTML claim beyond committed receipt hashes is made.
- **Uncertainty:** With `N = 7` synthetic cases (`D = 2`, `U_abstain = 5`, `P = 1`), statistical precision is wide and covers only two Florida policy sources. These 7 cases are now opened and cannot be reused as a blind holdout.

## Workflow skill checks & isolated reproduction receipts

- **Project skills read:** `.omp/skills/independent-review/SKILL.md`, `.omp/skills/source-evidence-gate/SKILL.md`, `.omp/skills/portfolio-evidence/SKILL.md` (plus `AGENTS.md`, `README.md`, `START.md`). Decision: keep all frozen facts, labels, predictions, adapter, evaluator, registry, and prior 8-case holdout untouched; enforce strict controlling-clause set equality and pre-eval vs native engine separation; verify provenance strictly from committed receipts.
- **Isolated blind-run byte comparison:** Re-ran both `36b0e93e` and `8cda7b88` twice each from `git archive` extractions into a clean temporary directory using `scripts/run_fresh_checklist_facts.py`; `cmp` confirmed `first == repeat == committed frozen predictions` for both old and new.
- **Deterministic scorer check:** `python3 -B scripts/score_fresh_checklist.py | cmp docs/florida-checklist-fresh-score-2026-12-06.json -` exited 0 (byte-identical).
- **Existing unit tests:** `python3 -B -m unittest discover -s tests -v` passed 173 tests in 2.346s.

```sh
# Reproduce both blind runs in isolation and verify byte equality
old_rev=36b0e93e78d33787f131158659f68b8f29bb7cbf
new_rev=8cda7b8828daf7e600d5c3ab89e305b9c1facc18
run_tmp=$(mktemp -d)
mkdir "$run_tmp/old" "$run_tmp/new"
git archive "$old_rev" typed_policy.py policy/florida-typed-clauses.json | tar -xf - -C "$run_tmp/old"
git archive "$new_rev" typed_policy.py policy/florida-typed-clauses.json | tar -xf - -C "$run_tmp/new"
for kind in old new; do
    if [ "$kind" = old ]; then rev="$old_rev"; else rev="$new_rev"; fi
    python3 -B scripts/run_fresh_checklist_facts.py --engine-root "$run_tmp/$kind" --revision "$rev" > "$run_tmp/$kind.json"
    cmp "$run_tmp/$kind.json" "docs/florida-checklist-fresh-predictions-$kind-2026-12-06.json"
done
rm -rf "$run_tmp"

# Reproduce deterministic score JSON
python3 -B scripts/score_fresh_checklist.py | cmp docs/florida-checklist-fresh-score-2026-12-06.json -
```
