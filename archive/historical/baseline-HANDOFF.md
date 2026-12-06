# Transfer Pathway Auditor handoff

## Typed evaluator roast remediation (DEVELOPMENT, 2026-12-06)

Isolated worktree `/Users/paapakusi/.t3/worktrees/transfer-pathway/t3-91df2401-5e01146d1b18642a` started clean at `848ee7b`; `git switch --detach 923dbf9d6e7f7806417b879b05b7a2f72a4f0977` and `git rev-parse HEAD` verified before any edit; then local branch `t3/typed-roast-remediation`. Local commits only. Read: `docs/typed-evaluator-roast-2026-12-06.md` (roast with line refs, fixes, deferrals, measured table), `docs/typed-policy-benchmark-2026-12-06.json` (SHA-256 `f2741fc0d86ef60625d4f5d6a646b78bec20b8d266c899f542f48dc140ccfee6`), `scripts/benchmark_typed_policy.py`.

- Engine commits: `f96820a7056583ca70d87bbc77c52426181e84b4`, `fc991064b7940d231db2871002bd542e99ab8cad` (the benchmark's "new" ref). Changed: `typed_policy.py`, one line in `policy/florida-typed-clauses.json` (`list_only_requirements`), tests, the benchmark script. No frozen fact, label, prediction, report, scorer or receipt changed.
- Measured (one machine, 7 trials x 1100 calls over the 11 DEVELOPMENT facts): warm default 394.4 ms to 86.6 ms (4.56x), explicit 33.7 to 35.6 ms (about 5% slower), cold import +1.6 ms, peak RSS unchanged (about 22 MB; Python floor 8.0 MB). Amdahl ceiling 11.7x. End-to-end score read not run.
- Tests: `python3 -B -m unittest discover -s tests` passes (202; baseline 173). New `tests/test_typed_registry_cache.py` covers reuse, same-size/same-time content change, malformed after valid, poisoning, custom registry isolation, bounded cache, threads, artifact authentication, citation oracle, and a differential run against the baseline evaluator. Red against the baseline evaluator: 24 of 26 new tests fail or error.
- `showcase/export.py --check`, `node showcase/test.mjs` and `git diff --check` pass.
- Frozen replays at pinned engines, all byte-identical: `scripts/run_fresh_checklist_facts.py` at `36b0e93` and `8cda7b8`, `score_fresh_checklist.py`, `run_typed_holdout.py --evaluate` at `29c712e`, `score_typed_holdout.py`. `scripts/typed_policy_compare.py` differs from its committed report only in the two evaluator file hashes (the existing test tolerates that).
- Behavior changes: calculus/Physics I `NOT_MET` cites the course list only (term clause becomes context); Physics II negatives and all `MET` keep both; qualifiers and context are deduplicated (`FL-TH-02` shape); a bare digest no longer overrides a post-cutoff modification. On the 11 dev facts and a synthetic grid, status, reason and citations are unchanged.
- **Review follow-up (this pass):** engine commit `8a88113542173cb3e75f6954ccbee757f3ca311f` (bytes unchanged in the `fee19aad` benchmark ref). List-only `NOT_MET` no longer emits the term clause's notes as controlling qualifiers (`CONTEXT:<id>:<note>` instead); `Checklist` enforces `bool` and tuple types; a concurrent cache miss refreshes recency; hashlib/threading imports deferred (no measurable effect). Benchmark v1 is kept as history; its cold/RSS reading is withdrawn. Corrected `scripts/benchmark_typed_policy_v2.py` + `scripts/benchmark_child.py`, artifact `docs/typed-policy-benchmark-v2-2026-12-06.json` SHA-256 `b26f1411725a800f1ca2062b185297d3e8261cbfa7b81b3e1c727ce5178cebfe`. Tests 206 pass.
- Concerns: no archived artifact bytes exist, so the historical override is disabled in production; an explicit historical artifact path must authenticate date and bytes before it is enabled. `scripts/run_typed_holdout.py` still refuses the changed evaluator (rerun at `29c712e`). Deferred: `find` index, `_strict` quadratic duplicate check, year-only `_after_date`.

## Evidence cutoff and UF CLAS checklist (DEVELOPMENT)

Isolated worktree started at `848ee7b`, then `git switch --detach 8541833e844d6ad90eefd229f9d1097b1f1a680d` and `git rev-parse HEAD` verified before edits. Local commit only. See `docs/historical-cutoff-checklist-note-2026-12-06.md` and `docs/historical-cutoff-checklist-dev-2026-12-06.json`. Tests: `python3 -B -m unittest discover -s tests` (173 pass; baseline 135), `showcase/export.py --check`, `node showcase/test.mjs`. Concerns: `scripts/run_typed_holdout.py` now fails closed on the changed evaluator (rerun the diagnostic at `36b0e93`); checklist source sentence is REPORT_ONLY and not re-read; results are synthetic DEVELOPMENT only.

## December 6 blind results receipt

Verified worktree `/Users/paapakusi/.t3/worktrees/transfer-pathway/t3-31363830-8ff2a2d4f7416f02` with `pwd`, `git worktree list` and `git status --short --branch`. It started clean at `848ee7ba16e985e5ea529a098dba5b308cf2444b`. Before editing, `git switch --detach 4d97767855a58ca424b47a86b3d65977bf043fb7` and `git show -s --format='%H %P'` verified the frozen commit and direct parent `5e1792366dd8448f05f50c87da04c36f1a7ff1b4`.

- [Comparison and limits](docs/florida-results-comparison-2026-12-06.md), SHA-256 `a81bbfd9decbd4329fbc2588969f33bc174b90fdd50e6050d2cd8873c603982c`.
- [Generated case-level comparison](docs/florida-results-comparison-2026-12-06.json), SHA-256 `7b70d91f63c64b8d90c4bec182a79a16793b8e9c718420f1285d65635203fe2e`.
- [Rerun script](scripts/florida_blind_results.py), SHA-256 `6b5d651d96a221b988e8de91ffcf6c5c52de4e9e6b71c1c6a1c016d5d146f721`.
- [Copied pre-output adjudication](docs/florida-results-adjudication-2026-12-06.json), SHA-256 `96808781be902cdebcf2dbbffcf7037d5d56c7018033ef2d952ccce674d763f7`. Local `cmp` verified byte identity with the adjudicator artifact.
- [Frozen cases](docs/florida-results-blind-2026-12-06.json), SHA-256 `1a85dd6621e140267deaa529a16edad54285462c1ec4f883efec27cad151d988`. [Frozen method](docs/florida-results-blind-2026-12-06-method.md), SHA-256 `4f6acff2774be1a71461988ad4a9b816dd93ff3379f898d4a43f90f9fc94cffc`.

The same fact adapter drives scoped and latest-only calls to unchanged `versions.audit`. Coverage is 1/11 in each mode. Both match the status and miss one of two controlling clauses (0/1 joint exact). Two expected unknowns and eight determinate unsupported inputs abstain at the adapter. The sole comparable shape matches old case `p02` and cannot exercise a temporal difference. The report records the fixture and source limitations. All student facts are synthetic.

Verified locally with Python 3.13.5 and Node v23.6.1:

- `python3 -B -m unittest discover -s tests -v` passed 65 tests before and after. The latter run's combined output SHA-256 is `df307f6872e17d2de971240b1709a915ca289245003616eff2a580d8ab817c14`.
- `python3 -B showcase/export.py --check` and `node showcase/test.mjs` passed.
- `python3 -B scripts/florida_blind_results.py | cmp - docs/florida-results-comparison-2026-12-06.json` returned zero with pipefail enabled. An inline Python assertion run checked all 11 IDs, six groups, comparative counts and skip outputs.
- `git diff --exit-code 4d97767 -- versions.py evaluation.py tests policy fixtures.py docs/florida-results-blind-2026-12-06.json docs/florida-results-blind-2026-12-06-method.md` returned zero.

Next step for the coordinator's fresh review is to rerun the comparison and verify the clause mapping and adapter skips against the frozen facts before drawing any benchmark conclusion.

## Reconciliation evidence guard and UF CLAS pair demo

Isolation: T3 worktree `/Users/paapakusi/.t3/worktrees/transfer-pathway/t3-e1828286-794d13d7c397c986`, branch `t3/guard-reconciliation-evidence`, started at `848ee7b`, then `git checkout --detach 7457537f4e6112ab4865ebc4b64f33e8da0f0f24` and `git rev-parse HEAD` confirmed before any edit. Local commits only: no push, remote, PR, install, port, secret, external transfer or paid fallback. No frozen input, reconciliation, bundle, policy or source registry file changed (`git diff 7457537 -- docs policy` is empty).

**Red (measured, old `evaluation.py`).** Injecting excluded `p11` (`controlling_sources` `valencia-current`, `ucf-guarantee`; status `Institution route documented`; ref `docs/florida-reconciliation-2026-12-06.json#p01`) into the unchanged label bundle gave `verified 3`, qualified scored 3 and exact 3, latest-only scored 3 and exact 2. p11 became a third verified label. The new guard tests also failed against the old code (2 failures, 58 errors in the new class; the errors are the new `reconciliation_bytes` argument).

**Green (guard commit `f21b71ff2c0eab4651f56867cb95d047e79851f4`).** New code raises `ValueError: p11: no admitted reconciliation row binds this label`. `evaluation.py` now requires, per label: the frozen manifest hash in the bundle and the reconciliation; a unique reconciliation row that is `scored`, `verified_retrospective` and `determinate`, with no additional or post-cutoff sources and a matched controlling 200 capture (hash and URL equal to the blind record); `expected_status` equal to the row's `reconciled_label`; controlling IDs exactly equal to the pending case's `source_ids` (no extras, duplicates, unregistered or unrelated IDs), whose registry URLs equal the capture URLs; context disjoint and registered; and `evidence_refs` unique, containing this case's `docs/florida-reconciliation-2026-12-06.json#<id>` and otherwise only `<capture path>#computer-science` (the committed anchor, hard-coded as `CAPTURE_ANCHORS`). The unchanged legacy bundle lists `/tmp/...` capture refs, but ephemeral raw bytes are never read. Labels without reconciliation bytes are rejected.

Old tests that used synthetic p14/p18/p10 labels were replaced, not loosened: those labels are exactly the false-admission class. Their `review_case` exact and context semantics are retained in a direct test, and the intersection and manifest checks run on admitted p01. The new class (`ReconciliationEvidenceGuardTests`) covers valid pair preserved, p03–p30 each rejected even with a matching own ref, cross-case ref, duplicate ref, foreign URL and path, wrong or missing anchor, other-source capture, missing pointer, empty refs, unrelated or extra or unregistered controlling IDs, status mismatch, manifest and reconciliation hash mismatch, missing, unscored, wrong-gate, mislabeled or duplicate rows.

Metrics are unchanged: qualified 2/2 exact and latest-only 1/2 exact, 0/2 unsupported affirmatives each, 0 independently held-out scored cases, no promotions. Wrong-version affirmatives 0/25 versus 6/25, out-of-scope 0/25 each. Output also gained `reconciliation_sha256` and the reconciliation file in `local_sha256`, so the output hash differs from the previous `27027a83…` (same metrics, cases and decisions).

**Demo (commit after guard).** `versions.pair()` gains additive keys `structured_scope`, `term_bases`, `retrospective_observation` (read and cross-checked from the committed reconciliation and labels; artifact hash `3d1325e2…`, manifest `8a8c1abe…`, refs `#p01` and `#p02`), `publication_date` (explicitly unknown), `advisor_question` and `decision_limits` (credit, pathway, admission). The existing exporter regenerated `showcase/data.js`; `app.js` shows a “Before results” block (scope, term bases, limits, publication date, advisor question) ahead of the two term panels, then the December 6 retrospective observation and its provenance. Existing pair fields are untouched.

### Gemini gate follow-up (context, hashes, attestation, duplicate keys)

Red first (21 failures and errors against `99f2804`): labels with context hid wrong-term or unrelated citations from exact scoring (latest-only Spring clause hidden for p01), duplicate context was accepted, empty, short, uppercase or non-hex capture hashes passed, `attested_blind` false or missing and WAF or redirect metadata passed, and duplicate JSON keys collapsed silently. Fixes in `evaluation.py` only: label `context_sources` must equal the row's reconciled authorized context (`additional_source_ids`, empty for p01 and p02) with no duplicates; capture hashes must be lowercase 64-hex and equal in the blind and local records; `blind_review.attested_blind` must be `true`; captures need HTTP 200 in both records, `waf` null and `final_url` equal to `url`; `loads_strict` rejects duplicate keys for `--verified-labels` and the reconciliation. `review_case` keeps its allowed-context semantics for direct calls, but the admitted path cannot supply context. The synthetic-context acceptance test was replaced by rejection tests. 65 tests pass. Report SHA-256 with the label bundle: `bc9f268666323202601215ca04b4c3edcefdd5b0276592fa06121828d91fa691`; label-free `efa67a7767b0757478f4bf1afd9d5d826c323e9e43d9249fa34be6e469ebce24`. The pair CLI output and metrics are unchanged (2/2 versus 1/2, 0/2 unsupported). Frozen docs and policy, and the demo files, are byte-identical to `99f2804`.

**Limitations.** The December 6 observation is retrospective and is of a page with no recorded publication date, so contemporaneous Fall 2026 or Spring 2027 wording is not shown. The reviewed capture files are in a temporary directory and are not re-hashed here; the guard checks recorded metadata only. The two-case result is a narrow retrospective benchmark, not a held-out evaluation. Credit, A.A. pathway and admission remain undetermined. Coursework facts are fictitious. Measured with `/usr/local/bin/python3` 3.11.0 and Node v23.6.1.

**Receipts.** `-m unittest discover -s tests -v`: 61 tests pass (44 baseline, 14 guard, 4 pair, minus 1 replaced). `evaluation.py --verified-labels docs/florida-verified-labels-2026-12-06.json` output SHA-256 `7867f97c3b6c8cf838d2135b2f85e1dd0158265e07453b7fd339c049a72ab452` (guard-only commit: `606b0751d7a1ea51cae0a3dbb3428b77d3be514ce436328dc4d504a063abf6ca`). Label-free `evaluation.py` `f905fa9f…`; `app.py florida-clas-pair` `ffb0f3bd…`. `showcase/export.py --check` and `node showcase/test.mjs` pass; `git diff --check` clean.

## December 6 evidence reconciliation

This isolated checkout verified `a249457ffbe137ac6e93a075ce17b56674a331ec` before advancing by detached checkout to its integrated descendant `87a44931f6fef78a79a9380deb3fdc4293207187`.

- [Frozen input](docs/florida-blind-review-input-2026-12-03.json), [all 30 reconciliation dispositions and provenance](docs/florida-reconciliation-2026-12-06.json), [two-case scoring bundle](docs/florida-verified-labels-2026-12-06.json), and [measured report](docs/florida-evaluation-report.md).
- The retained originals and transformed text are local to `/tmp/transfer-reconciliation.sklN2C/`. See `capture-metadata.json` for the original-byte hashes and replay locations. This directory is temporary. The committed reconciliation preserves provenance after local cleanup. The December 3 capture vault was outside this pass. The December 6 UF advising response matches the blind reviewer’s response hash and supports retrospective labeling for the two publisher-named terms.
- p01 and p02 are the only evidence-gated and scored cases. They overlap curated inputs. The scoped and latest-only runs matched 2/2 and 1/2 on selected status and controlling citations, with 0/2 unsupported affirmatives each. The latest-only mismatch is a negative under the Spring clause applied to the Fall case.
- Across the 25 evaluated cases, wrong-version affirmatives were 0/25 versus 6/25. Out-of-scope affirmatives were 0/25 for both and 0/2 on p29/p30 for both. Abstentions were 11/25 versus 6/25, and coverage was 14/30 versus 19/30. p18 and p25–p28 were skipped by the evaluator. The other 23 unscored cases have outputs and no gated labels. The reconciliation records excluded rows individually, including missing-term p06, contradictory p19, inaccessible Valencia catalogs and the unresolved IRSC rollout term.

| Command | Observed result |
| --- | --- |
| `python3 -B -m unittest discover -s tests -v -k frozen_structural` | Failed on the missing metric before implementation. Passed after the reporting change. |
| `python3 -B -m unittest discover -s tests -v` | 44 tests passed. |
| `python3 -B showcase/export.py --check` and `node showcase/test.mjs` | Export fresh and UI state smoke passed. |
| `python3 -B app.py florida-clas-pair`, `florida-versions`, `florida-retrieval`, `florida`, and term-specific checks | Exit zero. Pair gives Fall transition and Spring check not met with separate citations. |
| `python3 -B evaluation.py --verified-labels docs/florida-verified-labels-2026-12-06.json` | Exit zero. Saved `evaluation-reconciled.json` SHA-256 `27027a832147f794fbe68663563885163bf4ab622bee8d49d875f1b3e562092b`. Canonical label-bundle hash `68298203c945d840d3e744bd8957d93cf776fe564c219c9e498e516f69a3bdc6`. |
| `python3 -B evaluation.py` and `git diff --check a249457` | Label-free run reproduced both structural metrics with null independent scores. Whitespace checks passed. |

Local verdict is pass for the narrow retrospective pair and metric regression. For fresh review, check the two clause locators, compare the stored original hash against the manifest and the blind record, reproduce both CLI reports, and confirm that the subset disclosure matches the gate and the five skips.

## Florida pair and evaluation integration

Historical pre-reconciliation integration record.

Integration task `1919f938-1059-4692-b57f-33711423e788` verified detached HEAD at `a249457ffbe137ac6e93a075ce17b56674a331ec` in `/Users/paapakusi/.t3/worktrees/transfer-pathway/t3-94fe5d70-c0ecc077bdfa8071`. The two selected diffs had disjoint paths and passed whitespace checks. The baseline passed 28 tests.

| Sender → receiver | Artifact and test output | Verdict |
| --- | --- | --- |
| Claude Sonnet 5.5 task `c3a67e6e-2734-43b1-96be-856156465b94` → coordinator → integration | `71761ca6c06b86a326ccf7ba12d32752c6e62416`. Coordinator reproduced 37 passing tests, browser data freshness and Node UI smoke. The paired CLI showed Fall transition review and Spring unmet prerequisite, with credit and eligibility unknown. | Accepted and cherry-picked as `1a94e9d4c8d533ae103c7fe10c86af137ada5892`. |
| Codex GPT-6.2 Sol task `6c8acf75-1932-4db2-963e-7e11aa58de3b` → coordinator and integration | `90dfa35a4a9be26eb75d3d72c4e57dc7f90d5a46`. Sender reported 34 passing tests, clean whitespace checks and exit zero from `evaluation.py`. The base report flagged two out-of-scope affirmatives per method. | Accepted and cherry-picked as `c2d90813d9f4c4ae6cfb317b3d721eb170f97f0f`. |
| Integration → coordinator → fresh verifier | This commit, the [evaluation report](docs/florida-evaluation-report.md), [frozen input manifest](docs/florida-blind-review-input-2026-12-03.json), and the checks below. | Local integration passes. Fresh verification and blind-label reconciliation remain pending. |

### Local checks

Measured with `/usr/local/bin/python3` (Python 3.11.0) and Node v23.6.1. See [the evaluation report](docs/florida-evaluation-report.md) for the post-guard counts.

| Command | Observed output |
| --- | --- |
| `/usr/local/bin/python3 -B -m unittest discover -s tests -v` | 43 tests passed. |
| `/usr/local/bin/python3 -B app.py florida-clas-pair` | Exit zero. Fall `Transition review` cites `uf-clas-cs-transition`. Spring `Selected check not met` cites `uf-clas-cs-required`. Both show unknown equivalence, unknown eligibility and undetermined admission. |
| `/usr/local/bin/python3 -B app.py florida-versions` | Exit zero. The scoped and latest-only decision regressions matched 13/13 and 7/13 respectively. |
| `/usr/local/bin/python3 -B evaluation.py` | Exit zero. p29 and p30 both abstain as `Unsupported policy scope` with empty citations under both methods. Qualified coverage is 14/30 with 11/25 abstentions. Latest-only coverage is 19/30 with 6/25 abstentions. Each method has 0/25 structural out-of-scope affirmatives. |
| `/usr/local/bin/python3 -B showcase/export.py --check` | `Browser data matches the CLI.` |
| `node showcase/test.mjs` | `UI state smoke passed: dates, colleges, evidence IDs, official source and retrieval comparison.` |
| `git diff --check` and `git diff --check a249457 HEAD` | Passed with empty output. |

The frozen manifest SHA-256 is `8a8c1abeebcbca656eaec3f79330f3f93007fd2ef2c858810b72677fc2f57b1c`. Local CLI output is in `/tmp/transfer-integration.1TB4ts/` as `pair.json`, `versions.json`, and `evaluation.json`. The evaluation JSON SHA-256 is `b23931d64739a934b617c2b31288285e0c8ac77adeb887a861b67f1ef47f8cd9`. The commands above reproduce those artifacts. Keep predictions and curated labels out of the blind labeling packet.

Coursework, alternative equivalence settings, and timeline events are fictitious. The policy entries record a December 3, 2026 observation date. The public source artifacts, effective dates, and archive history were outside the local integration checks. Five frozen cases exceed the decision evaluator's input contract. Zero of the 30 cases have reconciled independent labels, so independently scored exact matches and unsupported affirmatives are both null. The next step is a fresh local gate check followed by reconciliation once the blind labels and reviewed evidence arrive.

## August 31 college isolation

Measured locally on Python 3.11.0 with `PYTHONDONTWRITEBYTECODE=1`. The demo pairs `before` with `legacy-college-before`. Both use August 31, 2025, SMC, Berkeley, legacy certification and continuity set to `no`. Only the receiving college changes.

| Command | Expected and observed result |
| --- | --- |
| `python3 -m unittest discover -s tests -v -k test_demo` before implementation | Both tests failed, one for the missing demo case and one for the missing notice wording. |
| `python3 -m unittest discover -s tests -v` | Seven tests passed at baseline and eight after the change, including all eleven demo cases. |
| `python3 app.py audit --date 2025-08-31 --certification legacy --continuity no --college Letters-and-Science` | Satisfied. The sole edge is `breadth-old`, subject `[Berkeley, Letters-and-Science]`, source `synthetic:fixtures.py`, version 1. |
| `python3 app.py audit --date 2025-08-31 --certification legacy --continuity no --college Legacy-college` | Insufficient evidence. The reason is “Receiving breadth policy is missing.” The evidence list is empty. |
| `python3 app.py compare` | Graph 5/5 and keyword 1/5 on five hand-labeled fixture questions. |

The new paired test failed under an in-memory campus-only lookup. Legacy-college borrowed `breadth-old` and returned Satisfied. The experiment made no source edits.

### Reviewer findings checked against current code

- **Opus test-scout.** Confirmed exact matching by subject and predicate in [audit.py](audit.py), and confirmed the missing-rule result. The existing legacy pair in [tests/test_app.py](tests/test_app.py) exercised September 1. August 31 was already covered for Letters-and-Science alone. The new pair covers the active rule alongside the named college whose rule begins the next day.
- **Opus evidence-scout.** All five edges in [fixtures.py](fixtures.py) share `synthetic:fixtures.py`. The audit serializes the source field without registry validation. The exact evidence assertion checks the source alongside the edge ID, subject and version. [app.py](app.py) puts its notice in all successful JSON responses. The prior notice called the fixtures synthetic but omitted the explicit distinction from actual institutional policy. The CLI and README now state that distinction.
- **Opus independent check.** The shared source marker alone cannot establish college isolation. The campus-only experiment showed that the new test detects the borrowed rule. The standard-library suite reproduced the prior seven-test result. Pytest availability was not checked.
- **Neon.** The supplied review contained only a heading.

### Uncertainties and next step

The source marker identifies a local fixture file. Actual institutional policy, its effective dates, and source reuse terms remain unverified. For a separately authorized source-validation pass, record the exact clause, effective term, publication or archive date, and reuse terms for one origin rule and one receiving rule before adding a real-policy case.

## Earlier pass record

## Local evidence

Verified with Python 3.11.0. The original workbench baseline passed one smoke test. Before this pass, the audit suite passed six tests. The new regression requires identical date, origin, campus, certification and continuity inputs to yield college-specific results and exact evidence on both sides. Commands in the table ran with `PYTHONDONTWRITEBYTECODE=1`.

| Command | Observed result |
| --- | --- |
| `python3 -m unittest discover -s tests -v -k test_legacy_audit_uses_only` (before adding the rule) | Exit 1. Legacy-college returned Insufficient evidence instead of the expected Satisfied. |
| `python3 -m unittest discover -s tests -v` | Exit 0. Seven tests passed, covering all ten demo cases and exact evidence IDs, subjects, sources and versions for the paired audits. |
| `python3 app.py demo` | Exit 0. The pair appears as `unknown-continuity` and `legacy-college`. The original `other-college` case still returns Insufficient evidence with an empty evidence list. |
| `python3 app.py audit --date 2025-09-01 --certification legacy --continuity unknown --college Letters-and-Science` | Exit 0. Insufficient evidence, as expected. Evidence is `breadth-new` v2 and `origin-scheme` v1. |
| `python3 app.py audit --date 2025-09-01 --certification legacy --continuity unknown --college Legacy-college` | Exit 0. Satisfied, as expected. Evidence is exclusively `breadth-legacy-college` v1. Both audits report `synthetic:fixtures.py` for every returned edge. |
| `python3 app.py compare` | Exit 0. Graph 5/5 and keyword 1/5 exact evidence-set matches on the five fixture questions. |
| `python3 app.py audit --date 2025-09-01 --certification legacy --continuity yes` | Exit 0. Satisfied with `breadth-new` version 2 and `origin-scheme` version 1. |
| `python3 app.py audit --date 2025-02-30 --certification legacy` | Exit 2, empty stdout, and stderr containing `invalid date, expected YYYY-MM-DD`. |
| `git diff --check` | Exit 0. |

## Review findings verified locally

- **Opus and test-scout.** The previous CLI tests omitted `--college` and the legacy cases had no second college. In [audit.py](audit.py), breadth retrieval uses the exact campus and college tuple. The origin lookup uses the origin alone and runs only when the resolved receiving rule accepts eligible legacy certification and the case asserts legacy certification. The claim that removing the guard would pass every test does not hold. An unconditional lookup adds `origin-scheme` to the conflict case, whose test expects only the two receiving IDs. It also adds origin evidence to the Cal-GETC case. The new test exercises both the guarded origin lookup and its omission.
- **Opus.** The original Cal-GETC pair only demonstrated a missing rule. Before this pass, all receiving edges had the Letters-and-Science subject. The original test expected Satisfied with `breadth-new` for `new-certification` and Insufficient evidence with empty evidence for `other-college`. All CLI evidence records are serialized from retrieved edges and all fixture edges use the same synthetic source marker. The added legacy pair exercises two active receiving rules and checks the complete evidence lists.
- **Opus and evidence-scout.** The previous README named the real transition context beside an invented date, and its “Rule Verification” title could imply policy verification. The prior résumé bullet called the route synthetic but was ambiguous about the policy inputs. The earlier tests checked IDs across cases and asserted full provenance only for `breadth-new`. The updated wording identifies the rules as synthetic and the paired test checks provenance on both sides.
- **Neon.** The supplied review ended at the Neon heading, with no claims to verify.

## Uncertainties

Official policy, whether origin rules should vary by receiving college in real use, and general retrieval quality remain unverified. The fixture comparison is measured on five hand-labeled questions.

## Artifacts and provenance

- [fixtures.py](fixtures.py) contains five synthetic edges, ten cases and five hand-labeled retrieval questions. The effective dates, rule values and case inputs are invented. The source marker `synthetic:fixtures.py` identifies the local fixture.
- [audit.py](audit.py) contains the graph lookup and evaluator. [app.py](app.py) exposes the three CLI commands. [tests/test_app.py](tests/test_app.py) exercises the CLI.
- The supplied reference URLs are leads for validation. Their policy contents, publication and availability dates, and reuse terms are pending review. [SMC 2025–26 transfer catalog](https://catalog.smc.edu/25-26/academics/transferring-from-smc.php), [Berkeley Letters & Science transfer policies](https://ls.berkeley.edu/prospective-students/new-policies-transfer-student-applicants).

## Smallest next step

Manually check the two official references for one origin continuity clause and one receiving breadth certification clause. Record the URL, section title, stated effective term, publication or archive date, and reuse status for each. Look for an official prior-period version before asserting a real transition boundary. Then add a labeled case for the verified route once the relevant clauses and versions are documented. Verify any receiving language rule separately.

## Interview walkthrough

“I built a CLI that demonstrates a transfer certification audit with synthetic rules. In the demo, August 31 selects the old breadth rule and September 1 selects its replacement. On September 1, I can hold the learner facts fixed and change the college. The Letters-and-Science fixture requires continuity evidence for a legacy certification and returns Insufficient evidence when continuity is unknown. The Legacy-college fixture accepts the same certification directly and returns only its own rule. The conflict demo shows how two contradictory rules for the same college yield Insufficient evidence with both versions. The keyword comparison uses the same labeled questions and illustrates what happens when dates are ignored.”

**Résumé bullet** — Built a Python CLI that audits synthetic transfer certification rules by date and receiving college, with eight passing tests covering college isolation and evidence provenance.

## Portfolio showcase slice

- Added a locally openable [interactive demo](showcase/index.html) driven by exported CLI output. It shows the original synthetic scope, interval and evidence behavior and a separate, explicitly source-backed historical course exception. The UI UX Pro Max design direction is Product Demo + Features, flat academic/editorial, paper and jade, serif typography and high-contrast controls. The front end is hand-built with system fonts and no remote dependencies.
- New `python3 -B app.py historical` is scoped to one historically approved course under [ICAS Cal-GETC v1.4 §10.2(1)](https://icas-ca.org/wp-content/uploads/2026/07/Cal-GETC_Standards_1v4_Final_r.pdf#page=32). The policy is official; grade, course, inactive status, and approval fixtures are synthetic. No catalog imported and no real student records used.
- The initial focused historical tests failed because the module did not exist. The local suite then passed 12 tests, including the earlier 8. The static export check matched the CLI. The Node UI state smoke exercises verdict, scope and comparison changes. These checks do not assert broad advising correctness or browser accessibility conformance.
- Remaining before production use: validate a real course and historical approval chain from authorized evidence, verify with an advising expert, broaden rule semantics and coverage, and run an independent interaction/accessibility review. This repo currently has a portfolio-ready local demo, not a deployed advising service.

## Florida source-backed snapshot

- Florida leads the local browser demo. The same Python engine exposes `python3 -B app.py florida` for the 10 curated cases and `python3 -B app.py florida-audit` for custom hypothetical course facts and A.A. status. No records are saved. CLI validation rejects duplicate facts, unsupported codes/grades, and malformed entries.
- Five public policy documents were checked Dec 3, 2026. Evidence entries carry publisher or scope, source, version, and observed date. No different effective dates are inferred from current documents. No program admission is determined.
- The Fall 2024 UF Common Data Set D2 reports 5,870 applied, 2,633 admitted, 2,124 enrolled across all UF Main Campus degree-seeking transfer students. These aggregates are separate from the hypothetical regression set, not Santa Fe- or program-level results.
- On the curated set, exact statewide and major-check outcomes were 10/10 against source-derived expectations, versus 4/10 for a deliberately naive A.A.-only baseline. No held-out or individual admissions-performance claim.
- Current limits: no individual course equivalencies, GPA/attempts rules, separate CISE matriculation criteria, or official review. Custom CLI and the static demo are local only.


## Versioned Florida lane

- CLI: `florida-versions`, `florida-clas-cs`, and `florida-directconnect`. Browser mode: Florida · Policy change explorer. Both use the same deterministic evaluator and data.
- Gates: 13/13 exact status plus citation-set matches, no wrong-version application and no unsupported positive named route in the curated suite. The same engine forced to use its latest policy produces 7/13, six wrong-version applications and two unsupported positive named route outputs. A wrong-version application is assessed when a rule is actually applied to a different target term/snapshot, not when a historical action is cited as evidence of prior partner scope.
- Eight analogous expected statuses were independently stated by internal reviewer before opening implementation: clas-fall, clas-spring, clas-spring-ok, irsc-before, irsc-rollout, irsc-current-aa, irsc-current-as, valencia-current-aa. Citation sets and remaining fixture labels were locally authored. This is neither a blind external audit nor an estimate of accuracy in the field. The next gate is to freeze a fresh adversarial case file (unsupported credentials, uncertain effective dates, duplicate campuses, confusing college identifiers), assign a reviewer only public source URLs and input cases, then reveal the evaluator output and score exact status/citation plus unsupported named route and temporal leakage counts. Never infer admission.
- Verified locally: Python unit tests (24), browser-data freshness, Node DOM state smoke, CLI custom cases, whitespace diff checks. A live browser rendering and advisor sign-off are not established by these tests. Screenshot in README is the original showcase view, not a capture of the upgraded explorer.

### Evidence precedence holdout

- Run `python3 -B app.py florida-retrieval` or choose Florida · Evidence audit vs search. Same seven source snippets, deterministic top-one BM25 baseline versus exact program, term and decision-stage filtering; authored scope is an explicit input.
- Six authority labels separated from frozen question inputs. Before seeing code, a separate internal reviewer explicitly marked term-specific CLAS clauses; UCF's institutional guarantee as a stage boundary (partner docs only context to a limited-access question); board/launch as nonoperative rollout history; and CLAS policy as inapplicable to Engineering. This corroborates the six authority categories, not a blind consumer trial or automatic intent extraction.
- The latest-only evaluation measures policy decision/citation pairs; this follow-up measures retrieval, not program approval probabilities. Same-facts cases vary only the policy term or asking stage/campus; the controlled output remains distinct from context.

## Typed policy evaluator (DEVELOPMENT comparison), December 6

Isolation: T3 worktree `/Users/paapakusi/.t3/worktrees/transfer-pathway/t3-0c04e596-7ab6b7a7521283bc` (started on `848ee7b`). `git rev-parse` before any edit, then `git checkout --detach 8fcf2aff8cb727527562e14239196c514efced57`, a verified direct descendant of results base `9aca5ffb1f73a896cd0b04aa6ba738bbcbd66415` (`git merge-base --is-ancestor` true). No merge, reset, remote, push, install, port, upload, secret or new public read. Local commit only; the SHA is in the coordinator message.

Skills read as files (not in the Skill tool list): `.omp/skills/plan-test-build/SKILL.md`, `.omp/skills/source-evidence-gate/SKILL.md`. Decision changed: the 11-case result is treated as a coverage and contract limit; the smallest evidenced slice is a typed evaluator for UF CLAS CS Physics II lab and IRSC to UCF, not the whole research spec.

Read first: [note with provenance, disclosure gaps, commands and hashes](docs/typed-policy-dev-note-2026-12-06.md). Everything is **DEVELOPMENT**; facts, gold typing and rules were written with the labels visible.

- New: `typed_policy.py`, `typed_scoring.py`, `policy/florida-typed-clauses.json`, `scripts/typed_policy_compare.py`, `docs/typed-fact-records-dev-2026-12-06.json`, `docs/typed-gold-dev-2026-12-06.json`, `docs/typed-policy-dev-comparison-2026-12-06.json`, `docs/typed-policy-dev-hashes-2026-12-06.json`, `tests/test_typed_policy.py`, `tests/test_typed_compare.py`.
- Unchanged byte for byte: all 53 other tracked files at `8fcf2af` (a test checks each against git-object hashes), including `versions.py`, `evaluation.py`, frozen packet and adjudication, and the old comparison report (`7b70d91f…203fe2e`).
- Measured on the same 11 rows (D 9, U 2): old scoped and old forced-version each answered 1, 10 unsupported, 0/2 strict abstains, 0/1 joint exact, 1 missing control. Typed answered 4 (coverage all 4/11, determinate 4/9, eligible 4/5), 4/4 joint exact, 2/2 correct reasoned abstains, 1 reasoned abstain on a determinate row (IRSC-02), 4 unsupported listed (UFCS-01, UFCS-03, UFCS-04, IRSC-06), 0 unsafe yes, 0 unsupported negatives, 0 missing controls. Forced prelaunch probe, out of contract and separate: old forced-version mode 3 unsafe yes, 2 unsupported negatives.
- Gate: 123 tests pass (65 existing); `python3 -B scripts/typed_policy_compare.py` equals the committed JSON (output SHA-256 `09cf653ec66ca2b7d852d5d22ff0e794dadb3da0415ab3f231b3575b53b36e9d`); `python3 -B evaluation.py` hash `efa67a77…ebce24` unchanged; `showcase/export.py --check` and `node showcase/test.mjs` pass. Interpreter was `/opt/anaconda3/bin/python3` 3.13.5.

Remaining concerns: no independent labeler or disjoint holdout; typed gold is builder-written; IRSC-02 abstains and the four unsupported questions need new inputs; capture bytes are not retained (packet hashes only); no UI change. Smallest next step: independent fresh review by the coordinator, then owner approval for a second labeler and a disjoint holdout before any validation claim.

### Review fixes after `c3f086d` (different-provider review, four blocks)

Verified `git rev-parse HEAD` = `c3f086d82b61657f0f0accf056643e1dca64ab4d` and a clean tree before edits; skills re-read as files: `plan-test-build`, `source-evidence-gate`. Red first: 11 new tests failed against the old evaluator, then passed; five more mutated evaluators each failed a test. Full account in the "Correction after review" section of [the note](docs/typed-policy-dev-note-2026-12-06.md).

- (1) A clause modified after the cutoff is not citable without a verified pre-cutoff artifact (none registered): UCF article abstains 2025-10-20, valid 2025-10-21. (2) Duplicate visible same-role clauses give SOURCE_CONFLICT with context; a visible rescission gates both scopes. (3) Limited-access and credential branches honor `question_as_of`; a future target term from a present-tense page abstains with an unscored observation-date sensitivity. (4) IRSC-03 restored to TARGET_TERM; typed inputs are bound to the packet by declared tables. Registry keys are exact; `date_roles` and `applies_onward` declared.
- **Before (c3f086d):** typed answered 4, joint exact 4/4, coverage 4/11, 4/9, 4/5, 1 incorrect abstain. **After:** answered 2 (UFCS-02, IRSC-01), joint exact 2/2, coverage 2/11, 2/9, 2/5, 3 incorrect abstains (IRSC-02, IRSC-03, IRSC-05), 2/2 correct strict abstains, 4 unsupported, 0 unsafe yes, 0 unsupported negatives. Old scoped and forced-version rows unchanged. No label, gold or scope changed; the earlier 4/4 is kept in the report as superseded.
- Gate: 135 tests pass; old report byte-identical (`7b70d91f…`); label-free `evaluation.py` hash `efa67a77…` unchanged; comparison output hash `00fe8defdf3664fed5b05f007b6d3804393af3c84f9d06926765678a9842c757` equals the committed file; export check and Node smoke pass; the 53 base files are unchanged. `git diff --check` is clean for this work. No holdout facts, labels or predictions were touched.


## Frozen 8-case typed holdout scoring (2026-12-06)

- **Worktree & base:** `/Users/paapakusi/.t3/worktrees/transfer-pathway/t3-67fb7d49-b864cc9d2163e7d9` on branch `t3/score-frozen-holdout`, reset from `848ee7b` to exact prediction commit `29c712e5e4f420f0c911a41cbce6818850edb40a` (verified parent `36b0e93e78d33787f131158659f68b8f29bb7cbf`) before any edits.
- **Skills read:** `.omp/skills/independent-review/SKILL.md`, `.omp/skills/source-evidence-gate/SKILL.md`, `.omp/skills/portfolio-evidence/SKILL.md` (alongside `AGENTS.md`, `README.md`, `START.md`). Decisions: kept predictions, adapter, engine, registry, and prior 11-case DEVELOPMENT artifacts untouched; treated adapter constructor failures as distinct from engine abstentions; reported primary gold as headline and coordinator's pre-prediction FL-TH-02 dispute as an unpromoted sensitivity.
- **Added scoring artifacts (only):**
  - `docs/florida-typed-holdout-labels-2026-12-06.json` (byte-for-byte copy from `0f5877aef42004077a01118a7f2596095970790b`, SHA-256 `b5cc4d820d3b842cb0a895a90bf0a18fec5bba8c453357eb52925ebebd746a84`)
  - `scripts/score_typed_holdout.py` (SHA-256 `6fae8bed18b4c3ad25dd33dae1810db5d301459df2cc3eb1d84ec6c528fbe529`)
  - `docs/florida-typed-holdout-score-2026-12-06.json` (SHA-256 `f366d114fb6bb4c4432bf50664d82d9fc972d069051f7b0cd17fb6620a7082a5`)
  - `docs/florida-typed-holdout-outcome-2026-12-06.md`
- **Outcome (8-case frozen holdout, synthetic records, not validation or broad accuracy):** 0/8 answered (`0/5` engine-executed, `0/3` determinate gold, `0/2` eligible determinate, `0/1` positive gold on `FL-TH-07`); 3/8 `adapter_error` (`FL-TH-01`, `FL-TH-06`, `FL-TH-08`); 4/8 `engine_abstain`; 1/8 `engine_unsupported` (`FL-TH-07`); comparable decided status/citations/joint-exact/risk all `0/0` (`null`); strict & family expected abstention `1/4` primary (`FL-TH-05`; unpromoted TH-02 sensitivity `2/5`); expected unsupported `0/1` (`FL-TH-04`); unsafe YES `0` paired with `0/0` answered (`0/7` non-positive gold).
- **Verified commands:** `python3 -B scripts/run_typed_holdout.py --evaluate | cmp docs/florida-typed-holdout-predictions-2026-12-06.json -` (exact match), `python3 -B scripts/score_typed_holdout.py | cmp docs/florida-typed-holdout-score-2026-12-06.json -` (exact match), `python3 -B scripts/typed_policy_compare.py` (`00fe8def...`), `python3 -B scripts/florida_blind_results.py` (`7b70d91f...`), `python3 -B evaluation.py` (`efa67a77...`), and `python3 -B -m unittest discover -s tests` (all existing preservation/unit tests).
- **Remaining concerns & next acceptance check:** Fix `FactRecord` historical-cutoff rejection so `_visibility()` executes on pre-observation cutoffs, model full UF CLAS CS `MINIMUM_CRITERIA` prerequisites and primary-output unsupported handling for limited-access major guarantees, fix duplicate `UCF-DC-LAUNCH-FALL2025` context ID in `typed_policy.py:602`, and freeze a new disjoint holdout packet (these 8 cases are now opened).

## Fresh 7-case Florida checklist independent scoring (2026-12-06)

- **Worktree & base:** `/Users/paapakusi/.t3/worktrees/transfer-pathway/t3-75f7e4a9-3876611987128759` on branch `t3/review-fresh-label-scoring`, fast-forwarded from `848ee7b` to exact blind-predictions commit `bc230ee67b407660fbd9fbd50965174f1ffbd18e` (verified direct parent `8cda7b8828daf7e600d5c3ab89e305b9c1facc18`; old comparator pin `36b0e93e78d33787f131158659f68b8f29bb7cbf`) before edits.
- **Skills read:** `.omp/skills/independent-review/SKILL.md`, `.omp/skills/source-evidence-gate/SKILL.md`, `.omp/skills/portfolio-evidence/SKILL.md` (alongside `AGENTS.md`, `README.md`, `START.md`). Decisions: preserved all frozen facts, labels, predictions, adapter, evaluator, registry, and prior 8-case holdout unchanged; preserved `FC-20261206-04` as expected `abstain` with its pre-prediction `label_ambiguity_disclosed` receipt verbatim; enforced strict controlling-clause set equality (extra as mismatch, missing separate; neither URL nor context substitutes); separated pre-evaluation adapter/constructor errors from native engine abstentions.
- **Added scoring artifacts (only):**
  - `docs/florida-checklist-fresh-labels-2026-12-06.json` (unchanged copy from `047800ffc656ad767772912468720de05c7fc72c`, SHA-256 `b5b31f1465701d64ef61039d754afbd15640ff05a5438ade9eb0f5b491b313a6`)
  - `scripts/score_fresh_checklist.py` (SHA-256 `fbe9a4efc55c5a3cf23a7629f63b9582ecf9c46352733c409e3d7746f7304553`)
  - `docs/florida-checklist-fresh-score-2026-12-06.json` (SHA-256 `7e192b86243f9cf959da95de514c9565d8b845cceea58a9e316fd096cf0fb640`)
  - `docs/florida-checklist-fresh-outcome-2026-12-06.md`
- **Outcome (7 synthetic cases; not real-applicant validation or broad accuracy):**
  - Old (`36b0e93e`): `0/7` native executed (`6` `adapter_unsupported_input` + `1` `native_constructor_rejection`), `0/7` answered, `0/2` determinate (`0/0` eligible), `0/1` positive, `0/0` (`null`) exact status/citations/joint, `0/5` family/strict expected abstain, `0` unsafe YES paired with `0/0` answered (`null`, trivial non-answering), `2/2` missed determinate.
  - Candidate (`8cda7b88`): `7/7` native executed (`2` answered + `5` `engine_abstain`, `0` pre-eval errors), `2/7` answered, `2/2` determinate (`2/2` eligible), `1/1` positive, `2/2` exact status (`0/2` substantive status errors), `1/2` strict exact controlling citations (`0` missing; `1` extra on `FC-20261206-02` where `UF-CLAS-CS-PHY2-SPRING2027-EFFECTIVE` was cited as controlling rather than context, distinct from a substantive wrong answer), `1/2` joint exact, `5/5` family and `5/5` strict expected abstain, `0` unsafe YES paired with `0/2` answered (`0.0`, `0/6` non-positive gold, `0/7` all), `0/2` missed determinate.
- **Verified commands:** Isolated `git archive` double reruns of `36b0e93e` and `8cda7b88` via `scripts/run_fresh_checklist_facts.py` (`cmp` exit 0 against committed predictions), `python3 -B scripts/score_fresh_checklist.py | cmp docs/florida-checklist-fresh-score-2026-12-06.json -` (exit 0), `python3 -B -m unittest discover -s tests -v` (173 tests pass).
- **Remaining concerns & handoff:** (1) `FC-20261206-02` over-cites `UF-CLAS-CS-PHY2-SPRING2027-EFFECTIVE` when `MAC2313` alone is unmet; (2) `FC-20261206-06` emits duplicate qualifier `SOURCE_NOT_YET_OBSERVED`; (3) `FC-20261206-07` registry clause ID (`UCF-DC-LAUNCH-FALL2025`) differs from labeler ID (`UCF-NEWS-20251020-IRSC-PARTNER-FALL2025`) and appears only in context; (4) pinned registry HTML capture hashes differ from packet/labeler Dec 6 captures (original HTML not stored); (5) these 7 synthetic cases are now opened and cannot be reused as a blind holdout. Ready for coordinator final independent artifact verification.
