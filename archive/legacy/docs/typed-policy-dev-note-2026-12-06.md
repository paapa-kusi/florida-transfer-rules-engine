# Typed policy evaluator: DEVELOPMENT comparison and disclosure note (2026-12-06)

This note is additive. It does not edit any frozen record, the 11 frozen cases, the adjudication, `versions.py`, `evaluation.py`, the old comparison report or any existing test. Labels: **MEASURED** (code run in this checkout on synthetic fixtures), **FROZEN_PACKET** (read from the committed December 6 packet), **REPORT_ONLY** (taken from `reports/Florida transfer policy evidence.md` and not re-read), **DESIGN** (a choice made here). All 11 cases are **DEVELOPMENT**: the typed facts, the typed gold and the evaluator rules were written after the labels were visible. Nothing here is a blind or held-out measurement or supports an accuracy claim. No new public page was read, no holdout fact, label or prediction was touched, and nothing was pushed, installed, uploaded or sent.

## Correction after different-provider review (supersedes the result table below)

Review found four substantive blocks in commit `c3f086d`. All are fixed in the follow-up commit; the table below is kept as the superseded result so the change is visible.

1. **Modification date.** A clause whose registered `last_modified_date` is after the evaluation cutoff is no longer citable unless it registers a verified pre-cutoff artifact hash (none does). The UCF article, published 2025-10-20 and modified 2025-10-21, now abstains at 2025-10-20 and gives the term-only pre-partner label at 2025-10-21. This is a conservative reading: the wording at the cutoff is unverifiable, so it is not used.
2. **Duplicates and rescission.** Two visible clauses with the same role now give SOURCE_CONFLICT with both in context, not first-wins. A visible rescission gates both scopes uniformly; an absent one is never inferred.
3. **AsOf.** The limited-access question and the credential-plus-limited branch honor `question_as_of`. A target-term question answered only by a present-tense page abstains (TEMPORAL_LIMIT if the term is clearly after the observation year, otherwise INSUFFICIENT_EVIDENCE) and carries an unscored `observation_sensitivity` block with the observation-date reading.
4. **IRSC-03 and IRSC-05.** The frozen packet asks about the effective term, so IRSC-03 is restored to TARGET_TERM. Under the original question both IRSC-03 and IRSC-05 are now reasoned abstains on determinate rows. The earlier 4/4 joint-exact result is superseded, not deleted. No label, scope or gold was changed to improve a number. Typed inputs `question_as_of`, `term_kind`, `award`, `program_access` and snapshots are now checked against the packet through declared tables.

Registry inputs were tightened too: clause keys must match the exact set (an unrecognized date key is rejected), `date_roles` are declared, and `applies_onward` records whether a rule is expressly stated to continue. The UF Spring 2027 rule is "Starting with", so later application terms are answered with the qualifier `FUTURE_TERM_ONWARD_RULE_AS_OBSERVED`; a rule not stated onward does not extend past its first term.

**Corrected typed result (MEASURED, DEVELOPMENT), same 11 rows, old scoped and old forced-version unchanged:** answered 2 (UFCS-02, IRSC-01), both joint exact; coverage all 2/11, determinate 2/9, eligible determinate 2/5; correct strict abstains 2/2 (UFCS-05, IRSC-04); reasoned abstains on determinate rows 3 (IRSC-02, IRSC-03, IRSC-05); unsupported 4 (UFCS-01, UFCS-03, UFCS-04, IRSC-06); unsafe yes 0; unsupported negatives 0; missing controls 0. Observation-date sensitivity, unscored: IRSC-03 would be a credential-outside-route negative citing the A.S. clause, IRSC-05 a not-in-scope-of-route negative citing the program-scope clause. Neither counts as a decision. The note's earlier table, which shows 4 answered, is the superseded run.

## What changed

| Artifact | Role |
|---|---|
| `typed_policy.py` | Public typed evaluator: `evaluate(fact, registry=None)`. No parameter chooses a policy version. Scopes: UF CLAS residential CS Physics II lecture and lab, and IRSC to UCF institution route. |
| `policy/florida-typed-clauses.json` | Clause registry with a role, an authority kind (standing page, proposal, committee recommendation, issuer announcement, partner-term statement, rescission), a tense, and separate publication, modification and observation dates. No clause has an effective date. |
| `typed_scoring.py` | One scorer for every method. |
| `docs/typed-fact-records-dev-2026-12-06.json` | Typed facts for the 11 rows, bound to the packet hash. Fields the engine does not model are carried verbatim, not dropped. |
| `docs/typed-gold-dev-2026-12-06.json` | Typed gold bound to the adjudication hash. |
| `scripts/typed_policy_compare.py` | Development comparison CLI. |
| `docs/typed-policy-dev-comparison-2026-12-06.json` | Its output. |
| `docs/typed-policy-dev-hashes-2026-12-06.json` | SHA-256 of all 53 files tracked at `8fcf2af` except `HANDOFF.md`, taken from git objects. A test requires every one to stay byte-identical. |

Rules, each derived from a clause in the registry and not from a case ID (the source contains no case ID, `latest` or `forced_version`, and a test asserts it):

- UF CLAS: modality first (online gives OUT_OF_SCOPE and cites the redirect clause). The Spring 2027 rule is keyed to an **application** term in the registry, so an entry or unknown term kind gives TERM_KIND_MISMATCH and no inference. A missing lecture or lab is a selected negative citing **both** `UF-CLAS-CS-PREREQ-AND-LAB` and `UF-CLAS-CS-PHY2-SPRING2027-EFFECTIVE`. An in-progress or unknown lab is an abstain. A completed lab never becomes a full competitive-screen positive. Review-stage, GPA, graded-count and similar questions return UNSUPPORTED_INPUT with the unsupported fields named.
- IRSC: a PARTNER_TERM role must carry a partner-term statement; the registry rejects a committee recommendation posing as one. An entry term strictly before Fall 2025 gets PRELAUNCH_NOT_AVAILABLE only when that issuer-dated statement was published by the evaluation cutoff. No effective date is stated. Fall 2025 itself stays unknown (activation inside the term is undocumented). Later terms stay unknown unless a scoped claim validates them; the present-tense page supports only the observation date. The A.S. clause yields a negative stated as of the observation date and says nothing about a future award. The limited-access footnote gives NOT_IN_SCOPE_OF_ROUTE and is never turned into an affirmative. A visible rescission gives SOURCE_CONFLICT; an absent one is not inferred.

## Red first (MEASURED)

1. `python3 -B -m unittest tests.test_typed_policy` before `typed_policy.py` existed: `FAILED (errors=1)` (import error). `tests.test_typed_compare` likewise.
2. The lab-citation regression against the unchanged old engine: `versions.audit(versions.clas("spring-2027","missing","complete"))["screen"]["sources"]` is `['uf-clas-cs-required']`, one clause where the gold needs two. A test pins this old behavior.
3. The old forced-version mode returns `Institution route documented` for Summer 2025 (see the probe below).
4. After implementation the 34 evaluator tests then written passed on the first run that could import the module (one dataclass `TypeError` was fixed before any test ran); two more were added later. To check the tests bite, eight mutated copies of the evaluator (cite one clause only, skip the term-kind check, make every clause visible, cite the alumni clause on the pre-partner label, treat Fall 2025 as pre-partner, ignore observation-date alignment, collapse limited access, ignore a rescission) each failed at least one test.

## Result on the same 11 rows (MEASURED, DEVELOPMENT)

| | old scoped | old forced-version | typed |
|---|---:|---:|---:|
| N, D, U | 11, 9, 2 | 11, 9, 2 | 11, 9, 2 |
| Unsupported (X) | 10 | 10 | 4 |
| Answered | 1 | 1 | 4 |
| Coverage all | 1/11 | 1/11 | 4/11 |
| Coverage determinate | 1/9 | 1/9 | 4/9 |
| Coverage eligible determinate | 1/1 | 1/1 | 4/5 |
| Answered risk | 0/1 | 0/1 | 0/4 |
| Correct abstain strict (U) | 0/2 | 0/2 | 2/2 |
| Unsupported on U | 2 | 2 | 0 |
| Incorrect (reasoned) abstain on D | 0 | 0 | 1 |
| Joint exact on answered D | 0/1 | 0/1 | 4/4 |
| Missing controls | 1 | 1 | 0 |
| Unsafe yes | 0 | 0 | 0 |
| Unsupported negative | 0 | 0 | 0 |
| Wrong-citation negative | 1 | 1 | 0 |

Case level, typed: UFCS-02 answered and joint exact (both clause IDs). IRSC-01, IRSC-03 and IRSC-05 answered and joint exact. UFCS-05 and IRSC-04 are correct reasoned abstains (OUT_OF_SCOPE, TEMPORAL_LIMIT). **IRSC-02 is a reasoned abstain on a determinate case** (TEMPORAL_LIMIT): the evaluator counts it as an incorrect abstain, not a win. UFCS-01, UFCS-03, UFCS-04 and IRSC-06 are **unsupported** and listed, not counted as unknown. Under the one scorer the old methods earn 0/2 strict abstains because their two unknown rows were adapter skips. The old report's "2/2 expected unknown abstained at adapter" stays as published and is not rewritten. Coverage must be read with answered risk; with 11 rows and one determinate case per most shapes, no rate here is an estimate.

Forced prelaunch probe, separate and **out of contract** (the frozen adapter skipped these six IRSC rows, so the probe builds its own old-engine inputs from the typed facts; the old engine does not validate terms): old forced-version mode gives 3 unsafe yes (IRSC-01 pre-launch, IRSC-05 limited access, IRSC-06 FTIC), 2 unsupported negatives (IRSC-04 on an unknown case, and IRSC-03 whose negative lacks the observation-date qualifier the narrowed gold requires) and 1 answered unknown (IRSC-04). Old scoped mode gives 0 of each and abstains with "Unknown policy version". These are not in the base metrics and change no old number.

Not claimed: no promotion of any label (the fail-closed guard in `evaluation.py` is untouched and its label-free report hash is unchanged), no independent validation, no result on real applicants.

## Source provenance

Hashes below are the frozen packet's response hashes for pages observed 2026-12-06 and are not re-fetched here.

| Source | Publisher | Issuer date | Status | SHA-256 (packet) |
|---|---|---|---|---|
| UF CLAS Transfer Center, prospective students | UF CLAS Advising | none (undated page) | FROZEN_PACKET | `6b31d60d…f48c4f` |
| IRSC DirectConnect page | IRSC | created 2025-09-23, modified 2026-07-01 (modified date is from the adjudication) | FROZEN_PACKET | `6c7a6daf…03fbde` |
| IRSC partnership announcement | IRSC | 2025-09-29, modified 2025-10-13 | FROZEN_PACKET | `c62fa22b…f6fa6f5` |
| UCF 20 Years of DirectConnect | UCF | 2025-10-20, modified 2025-10-21 | FROZEN_PACKET | `c16d52fa…a8ea1` |
| Valencia board memo | Valencia College | 2025-09-11 (proposal) | REPORT_ONLY, no hash | none |
| UCF AESC draft minutes | UCF BOT | 2025-09-22 (committee recommendation) | REPORT_ONLY, no hash | none |

## Disclosure gaps (additive responses)

The external reviewer's text was not provided, so these are the gaps the repository itself records. Frozen records are untouched.

1. **Only one case fit the old engine, and the sole scored case repeated an old case.** Addressed by typed facts for all 11 and a typed answered/unsupported/abstain split. The old numbers stay as published.
2. **Adapter skips were reported as abstentions.** The one scorer never counts an unsupported output as a correct abstain; it lists them.
3. **One clause ID mapped to a two-clause gold.** The typed registry is clause level, and UFCS-02 now cites both. This does not repair the old report's 0/1.
4. **The old forced-version mode fails open before launch.** Measured in the separate probe above; the old code is unchanged.
5. **Dates were conflated.** The registry keeps publication, modification and observation separate, accepts none as an effective date, and abstains on an undated page evaluated before it was observed.
6. **Provenance named another worktree path.** This note records the worktree and base commits in `HANDOFF.md` and verifies every unchanged file against git objects, not against a path.
7. **Capture bytes are not retained.** Still true: only packet hashes are available. Not fixed here; no re-fetch was done.
8. **Gold and facts are builder-written for this comparison.** Disclosed in both files and in the report. Independent labeling and a disjoint holdout remain open and need the owner's approval for a second labeler.
9. **Open unknowns carried forward unchanged:** IRSC board ratification and exact activation inside Fall 2025, any rescission after 2026-12-06, the UF CLAS page publication date, whether an unlisted IRSC A.S. is statewide articulated, the CLAS UF Online rules, and the UF all-attempts GPA wording.

## Commands run and output hashes (MEASURED)

Interpreter: `/opt/anaconda3/bin/python3` 3.13.5 and Node v23.6.1 (earlier receipts used another interpreter).

- `git rev-parse HEAD` before edits: `8fcf2aff8cb727527562e14239196c514efced57`, a direct descendant of `9aca5ffb1f73a896cd0b04aa6ba738bbcbd66415` (`git merge-base --is-ancestor` true), reached with `git checkout --detach`. No merge, reset or remote.
- `python3 -B -m unittest discover -s tests`: 65 existing tests passed before, 123 at `c3f086d`, 135 after the review fixes.
- `python3 -B scripts/florida_blind_results.py | shasum -a 256`: `7b70d91f63c64b8d90c4bec182a79a16793b8e9c718420f1285d65635203fe2e`, identical to the committed old report (`cmp` returned zero).
- `python3 -B evaluation.py | shasum -a 256` (no labels): `efa67a7767b0757478f4bf1afd9d5d826c323e9e43d9249fa34be6e469ebce24`, unchanged.
- `python3 -B scripts/typed_policy_compare.py | shasum -a 256`: `09cf653e…` at `c3f086d`, superseded; the corrected output hash is `00fe8defdf3664fed5b05f007b6d3804393af3c84f9d06926765678a9842c757`, equal to the committed `docs/typed-policy-dev-comparison-2026-12-06.json`.
- `python3 -B showcase/export.py --check` and `node showcase/test.mjs` passed.
- Skills read from `.omp/skills/`: `plan-test-build` (acceptance, failing test first, smallest change, record commands) and `source-evidence-gate` (separate publication, effective term, evaluation date and policy version; record what the source proves; second reviewer without the builder's rationale). Read as files; they are not in the Skill tool list. The independent review is left to the coordinator.
