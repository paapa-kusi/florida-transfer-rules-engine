# Transfer Pathway Auditor engineering upgrade brief

Research draft measured against product revision `fa16d88001f1b4444c8315ff8e029827fcdc0254`. Scope covers the normal CLI and browser, the live adapter and scoring path, and the tracked synthetic fixtures exercised by verification. Changes in Phase 1 CI and documentation are outside this revision. No implementation or release score was produced for this brief.

## Complexity baseline

Radon 6.0.1 reported 759 Python blocks with mean CC 4.48 for `cc -s -a .`. That directory walk excludes hidden Python files. The function and method inventory below uses `radon cc -j --show-closures` with the tracked Python paths explicitly named, including `.github/ci`. Lizard 1.17.31 scanned JavaScript with `lizard -l javascript -C 10 -w showcase .github/ci`. The tools count branching differently. Compare the same function with the same tool when measuring a change. Radon's aggregate `Checklist` class metric is CC 21 and the constructor is listed individually. Archive scope includes historical scripts still stored under `scripts/`.

The inventory contains 75 functions and methods at CC ≥11 (52 product, 10 archive, 9 support, 4 tests).

**Product acceptance target** is CC ≤10 for every current Python and JavaScript function or method in the live product inventory. The Python scope follows `.github/ci/coverage.py` at the baseline. Browser scope includes both shipped application scripts. Tests, CI and replay/benchmark tools remain visible in the inventory and are outside that target. Retain existing public entry points and prove behavior on the frozen synthetic development and regression outputs before any declared-engine migration.

| CC | Function or method | File | Scope |
| ---: | --- | --- | --- |
| 71 | `_summarize` | `scripts/score_fresh_checklist.py:329` | archive |
| 66 | `_summarize` | `scripts/score_typed_holdout.py:217` | archive |
| 43 | `_case` | `dev_adapter.py:255` | product |
| 39 | `_build` | `prediction_bridge.py:216` | product |
| 36 | `_project` | `score_typed.py:206` | product |
| 36 | `_score_case` | `scripts/score_typed_holdout.py:95` | archive |
| 35 | `independent_review` | `evaluation.py:128` | product |
| 35 | `main` | `scripts/benchmark_typed_policy_v2.py:77` | support |
| 35 | `_score_case` | `scripts/score_fresh_checklist.py:207` | archive |
| 35 | `score_case` | `typed_scoring.py:20` | product |
| 34 | `_validate_contact` | `dev_adapter.py:317` | product |
| 34 | `_reviewed_mapping` | `prediction_bridge.py:133` | product |
| 31 | `score` | `score_typed.py:442` | product |
| 30 | `check_bindings` | `scripts/typed_policy_compare.py:94` | support |
| 30 | `summarize` | `typed_scoring.py:62` | product |
| 29 | `verified_labels` | `evaluation.py:79` | product |
| 28 | `_claims` | `dev_adapter.py:115` | product |
| 28 | `Checklist.__post_init__` | `typed_policy.py:429` | product |
| 26 | `main` | `scripts/benchmark_typed_policy.py:207` | support |
| 25 | `UnresolvedControlTests.pair` | `tests/test_unresolved_controls.py:38` | tests |
| 25 | `_Run.controls` | `typed_policy.py:760` | product |
| 24 | `_promotion` | `score_typed.py:402` | product |
| 24 | `adapt` | `scripts/run_typed_holdout.py:91` | archive |
| 24 | `Registry._evidence` | `typed_policy.py:549` | product |
| 23 | `admitted_rows` | `evaluation.py:39` | product |
| 22 | `evaluate_packet` | `dev_adapter.py:412` | product |
| 22 | `_checklist` | `typed_policy.py:916` | product |
| 21 | `_case_fields` | `dev_adapter.py:187` | product |
| 21 | `report` | `evaluation.py:210` | product |
| 21 | `_validate_manifest` | `score_release.py:82` | product |
| 20 | `normalize` | `prediction_bridge.py:53` | product |
| 20 | `_packet_view` | `prediction_bridge.py:103` | product |
| 20 | `_validate_gold` | `score_typed.py:144` | product |
| 19 | `DefensiveInputs.test_pinned_pair_never_scores_a_case_with_unknown_cutoff_wording` | `tests/test_defensive_inputs.py:201` | tests |
| 16 | `_bootstrap` | `score_typed.py:311` | product |
| 16 | `render_text` | `score_typed.py:541` | product |
| 15 | `audit` | `florida.py:47` | product |
| 15 | `_run` | `score_release.py:278` | product |
| 15 | `_validate_output` | `score_typed.py:175` | product |
| 15 | `static_metrics` | `scripts/benchmark_typed_policy.py:162` | support |
| 15 | `build_report` | `scripts/typed_policy_compare.py:184` | support |
| 14 | `_validate_capture_plan` | `prediction_bridge.py:180` | product |
| 14 | `scoped` | `retrieval.py:49` | product |
| 14 | `_summarize` | `score_typed.py:362` | product |
| 14 | `inventory` | `scripts/replay_historical.py:229` | support |
| 14 | `_row_explanation` | `scripts/score_fresh_checklist.py:120` | archive |
| 14 | `update` | `showcase/explorer/explorer.js:52` | product |
| 13 | `parse_course_facts` | `florida.py:149` | product |
| 13 | `main` | `scripts/replay_historical.py:262` | support |
| 13 | `main` | `scripts/score_fresh_checklist.py:510` | archive |
| 13 | `update` | `showcase/app.js:31` | product |
| 13 | `DifferentialAgainstBaselineTests.test_checklist_citations_follow_an_independent_oracle_on_every_status_combination` | `tests/test_typed_registry_cache.py:505` | tests |
| 13 | `_Run.out` | `typed_policy.py:729` | product |
| 13 | `audit` | `versions.py:94` | product |
| 12 | `_document` | `score_typed.py:122` | product |
| 12 | `category` | `scripts/replay_historical.py:209` | support |
| 12 | `adapt` | `scripts/run_fresh_checklist_facts.py:73` | archive |
| 12 | `scoped_registry` | `scripts/run_fresh_checklist_facts.py:129` | archive |
| 12 | `main` | `scripts/run_fresh_checklist_facts.py:188` | archive |
| 12 | `Clause.__post_init__` | `typed_policy.py:373` | product |
| 12 | `_Run._unproven_term` | `typed_policy.py:826` | product |
| 12 | `_restricted_major` | `typed_policy.py:881` | product |
| 11 | `evaluate` | `audit.py:58` | product |
| 11 | `_packet_contacts` | `dev_adapter.py:389` | product |
| 11 | `_metric` | `score_typed.py:340` | product |
| 11 | `probe` | `scripts/probe_task4_dev_schema.py:15` | product |
| 11 | `replay` | `scripts/replay_historical.py:181` | support |
| 11 | `showVersions` | `showcase/explorer/explorer.js:132` | product |
| 11 | `UnresolvedControlTests.test_unknown_rescission_term_kind_cannot_be_excluded_by_its_bound` | `tests/test_unresolved_controls.py:389` | tests |
| 11 | `FactRecord.__post_init__` | `typed_policy.py:292` | product |
| 11 | `Checklist.from_json` | `typed_policy.py:460` | product |
| 11 | `Registry._visibility` | `typed_policy.py:584` | product |
| 11 | `_Run._inapplicable` | `typed_policy.py:841` | product |
| 11 | `_credential` | `typed_policy.py:1030` | product |
| 11 | `_evaluate` | `typed_policy.py:1092` | product |

## Maintainability and size

Physical LOC counts UTF-8 text lines in tracked baseline blobs, including blank lines and comments. Binary screenshots count toward bytes and files only. Product includes the 17 live Python files in the CI inventory plus the two shipped browser views and their HTML/CSS. Tests include unittest files and the two Node smoke scripts. Documentation includes reports, research notes, tracked docs and screenshots. The archive includes the historical archive, two overnight planning files, and five standalone pinned-history drivers or scorers. Other overnight paths are outside the inventory. The support row includes CI, benchmarks, the active comparison and replay tooling, and the browser audit utility. Policy data and generated browser data have their own row so a future migration cannot claim a code reduction by shifting executable logic into data.

| Scope | Tracked files | Text files | Physical LOC | Bytes |
| --- | ---: | ---: | ---: | ---: |
| product | 23 | 23 | 5,635 | 296,080 |
| tests | 19 | 19 | 5,309 | 319,302 |
| docs | 129 | 58 | 18,284 | 25,316,875 |
| archive | 10 | 10 | 2,315 | 188,654 |
| policy and generated data | 9 | 9 | 363 | 110,029 |
| support | 19 | 19 | 2,044 | 100,138 |

Of 33,950 scoped physical text lines, 5,635 are in the product inventory. Documentation contains 71 binary screenshots. Use the measured product LOC to compare against the final migration, with each deletion checked for scope parity.

Radon MI is a per-file heuristic. High branch counts and file size help explain the low product scores, but extraction alone can improve MI without simplifying the behavior. Full per-file JSON is in `pinned-mi.json` and `pinned-raw.json`. Raw LOC includes physical lines. SLOC and LLOC below are Radon's source and logical line measures.

| Python scope | Files | LOC | SLOC | LLOC | MI A / B / C |
| --- | ---: | ---: | ---: | ---: | --- |
| product | 17 | 4,481 | 3,744 | 3,177 | 11 / 3 / 3 |
| tests | 17 | 5,097 | 4,462 | 3,808 | 14 / 3 / 0 |
| archive | 5 | 1,742 | 1,547 | 683 | 4 / 1 / 0 |
| support | 8 | 1,363 | 1,133 | 907 | 7 / 1 / 0 |

| Python file | MI (grade) | LOC | SLOC | LLOC |
| --- | ---: | ---: | ---: | ---: |
| `typed_policy.py` | 0.00 (C) | 1,127 | 910 | 904 |
| `dev_adapter.py` | 0.94 (C) | 489 | 422 | 364 |
| `score_typed.py` | 3.62 (C) | 638 | 523 | 417 |
| `tests/test_unresolved_controls.py` | 10.87 (B) | 481 | 444 | 336 |
| `score_release.py` | 11.19 (B) | 359 | 306 | 300 |
| `evaluation.py` | 14.32 (B) | 317 | 290 | 193 |
| `tests/test_score_typed.py` | 15.45 (B) | 466 | 430 | 354 |
| `tests/test_defensive_inputs.py` | 16.45 (B) | 375 | 351 | 261 |
| `prediction_bridge.py` | 16.67 (B) | 417 | 351 | 299 |
| `scripts/score_fresh_checklist.py` | 18.06 (B) | 655 | 593 | 183 |

## Overlap and reachability

- `versions.audit` directly answers the UF CLAS term change and DirectConnect route and is used by the CLI, explorer export, retrieval and the version comparison. `typed_policy` also models these policy families, and its cutoff and authority semantics differ deliberately. Begin migration with one CLAS check and keep the latest-only baseline callable for scoring.
- `florida.audit` handles a Santa Fe-to-UF snapshot with letter grades and program requirements. It shares evidence combinators with the typed engine, but still has its own scope/data shape. The Cal-GETC rule in `historical.evaluate_course` and the fictional graph in `audit.evaluate` are separate rule families wired into the public CLI and browser export. Treat these as compatibility surfaces when consolidating evaluator mechanics. An observed use of old Florida or California logic does not justify a silent output change.
- `typed_scoring.py` scores the older development comparison. `score_typed.py` is the evaluator-agnostic release scorer and `score_release.py` enforces artifact binding and custody around it. The two historical scorers each implement overlapping row classification and aggregation, with different packet semantics and digests. Historical replay executes pinned Git snapshots. Remove a live-tree historical copy only after checking direct script callers, tests and pinned output digests. Leave the published receipt bytes reproducible.
- The original CLI-dispatch complaint is already resolved. `app.main` registers handlers through a dispatch table. The existing common evidence operators and authority checks already remove some duplication. Sweep candidates should begin with the standalone historical scorer/driver working copies, not the demonstrably live CLI or active comparison. No individual branch was conclusively shown to be unreachable. An uncovered branch is insufficient evidence for deletion.
- `_Run.controls` and `_checklist` both bind the checklist to the course list and term rule. They protect different stages, early authority and result construction. Share the same lookup only after paired strict and default mode tests prove the priority of missing wording, conflict, wrong term and admission-scope checks. Existing output normalization already deduplicates qualifiers, and the checklist tests already exercise minimum controlling citations. Reproduce a residual bug before changing either rule.

## Timing baseline

Matched local run on one host with CPython 3.13.5. It used the committed `scripts/benchmark_child.py` and the same synthetic development fact file as the corrected historical receipt. The measured source and registry blobs were extracted from each specified Git revision. The baseline revision also needs its own `evidence.py`. The runner rotated ref order across 21 fresh child processes per mode and revision. p95 uses nearest rank, the twentieth of 21 measurements. Each warm loop makes 1,100 evaluations; the per-call column divides each trial's loop time by 1,100 and describes trial-average latency. It cannot describe individual-query tails.

| Revision | Import (ms) | First call after loading facts (ms) | Second call (ms) | Warm default 1,100 calls (ms) | Warm default average per call (μs) | Prepared registry 1,100 calls (ms) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `923dbf9` | 46.311 / 55.063 | 0.532 / 0.657 | 0.424 / 0.488 | 464.995 / 501.691 | 422.723 / 456.083 | 40.793 / 49.952 |
| `fee19aa` | 49.229 / 53.860 | 0.803 / 0.906 | 0.118 / 0.135 | 102.956 / 113.979 | 93.596 / 103.617 | 42.333 / 53.523 |
| `fa16d88` | 52.959 / 60.846 | 0.659 / 0.852 | 0.130 / 0.206 | 123.167 / 155.603 | 111.970 / 141.457 | 58.008 / 72.046 |

Each value is p50 / p95. Host is macOS-26.7.3-x86_64-i386-64bit-Mach-O.

The earlier corrected receipt measured 446.0 → 98.3 ms at p50 for the 1,100-call warm loop (`923dbf9` → `fee19aa`, seven trials). It retained median/min/max only. The Phase 1 CI smoke receipt `build/ci/benchmark-3.13.json` confirms the `fa16d88` evaluator and registry hashes on this fixture. In that separate five-trial run, the warm loop measured 206.85 ms median and the complete report flow measured 213.48 ms median. The matched trial artifact `timing-paired.json` retains per-trial samples and hashes. End-to-end p95 remains unmeasured. The microbenchmark describes this fixed development workload on this host.

## Public design references

Reviewed 2026-12-06. The brief paraphrases these sources and reuses no code or datasets.

- **OpenFisca** documents dated parameter values, legislative references per value, and evaluation with period-selected parameters. The typed clause registry already carries dates and sources. The gap is making the supported live routes select those records through one policy path while keeping later observation distinct from applicability. Check the example YAML and the dated-value explanation. [OpenFisca parameters documentation](https://openfisca.org/doc/coding-the-legislation/legislation_parameters.html)
- **Catala**, Merigoux, Chataing and Protzenko, published 2021, expresses statutory defaults and exceptions directly. Apply the design principle to reviewed precedence and explicit conflicts or exceptions in the current typed registry. Existing uncertainty and exact wording checks must survive the migration. Check the open-access paper’s abstract and the conflict example. [Catala, PACMPL](https://doi.org/10.1145/3473582)
- **El-Yaniv and Wiener**, published 2010, formalize the relationship between selective classification risk and coverage under their study assumptions. For this deterministic engine, report answered coverage alongside decided-case errors and distinguish a warranted abstention from a parser failure. Check the paper abstract and its coverage definition. [On the Foundations of Noise-free Selective Classification](https://jmlr.org/papers/v11/el-yaniv10a.html)

These references guide architecture and evaluation design. They provide no comparable Florida transfer benchmark.

## Ranked improvements

Approximate effort is hands-on engineering time. Evidence and acceptance apply to each slice.

| Rank | Evidence | Move | Success | Effort |
| ---: | --- | --- | --- | --- |
| 1 | `dev_adapter._case` CC 43 combines packet scope, binding, evaluation, invariants and projection. | First milestone below. Split these steps in place with guard clauses and narrowly named helpers. | Every touched function ≤10. Identical development verdicts and serialized output. | ½–1 day |
| 2 | `prediction_bridge._build` CC 39, `score_typed._project` CC 36, `evaluation.independent_review` and `typed_scoring.score_case` CC 35, several validators CC 34. | Move scope checks, parse boundaries and output verification into the units that own those contracts, then revise remaining hotspots in descending order. | Touched functions ≤10. Malformed, absent and valid inputs preserve exact behavior, including fail-closed ordering. | 2–3 days |
| 3 | `_Run.controls` CC 25, `Registry._evidence` CC 24 and `_checklist` CC 22. | Separate role collection, authority resolution and outcome construction while retaining existing Registry and Output contracts. | Every live product function ≤10 after iterating through the full table. Exact term, citations, context and qualifiers preserved against current outputs and regression oracles. | 2–4 days |
| 4 | The public sealed-run finding reports a coursework schema abort. Historical adapter notes also report a constructor failure. | Exercise every declared coursework, term and date state against the actual adapter using synthetic input. Give every recognized state an explicit mapping or controlled unsupported result. | Every declared state reaches the expected output or controlled rejection. Counterexamples show no promotion of unknown evidence. | 1–2 days |
| 5 | The published output-dedup and minimum citation tests pass on addressed examples. Legacy and typed citation semantics are still distinct. | Run a generated minimum-evidence matrix over supported checklist and route statuses. Fix any reproducible residual over-citation or qualifier issue in a separate behavior change. | Exact controlling clause sets, disjoint context, unique qualifier tokens, one independent oracle across the matrix. | 1–2 days |
| 6 | The historical packets score small samples with limited decided coverage. | Before migration tuning, generate 100+ cases from reviewed registry cases and independent policy oracles. Freeze distinct rule families across dev and holdout, including boundary, conflict and abstention cases. | Family-disjoint freeze with n, case provenance and predetermined denominators. Independent check prevents engine output becoming reference labels. | 2–4 days |
| 7 | CLI version checks overlap the typed evaluator. The latest-only runner is an intentional comparator. | Migrate the UF CLAS term pair first, with an explicit compatibility projection for the current public JSON. Use existing registry and types, then migrate the other routes in reviewed slices. | Exact synthetic compatibility for each migrated route, one evaluator authority path for migrated checks, and lower measured product LOC at scope parity. | 3–5 days |
| 8 | `score_typed`, `typed_scoring` and historical scripts compute overlapping metrics with packet-specific contracts. | Keep one live generic scorer and route new comparisons through it. Move proven replay-only copies out of live inventory while preserving pinned replay. | Same historical receipt digests. Shared metric definitions report n, 95% intervals, coverage, exact citations, abstention correctness, unsafe YES, precision and recall. | 2–3 days |
| 9 | `fa16d88` is faster in the warm default loop than `923dbf9`, and remains slower than an explicit prepared registry. | Pass an immutable prepared registry across a verified batch where lifecycle is already explicit. Measure CLI end-to-end separately using equivalent facts and capture state. | Reviewed cache invalidation and immutability behavior. Report trial p50/p95 without trading away exact evidence checks. | 1–2 days |
| 10 | Current baseline compares deterministic methods; browser/docs carry substantial visual evidence. | Keep the project framed as a rules engine. Make the later benchmark result and screenshot evidence easier to find from the existing entry points and preserve historical paths. | Published claims use reproducible measures and explicit fixture scope. Evidence inventory documents any storage move and verifies retained hashes. | ½–1 day |

### First implementation milestone

After Phase 1 passes, capture baseline synthetic outputs through `evaluate_packet`, along with the relevant adapter unit tests and the CLI explorer export check. Refactor only the CC 43 `dev_adapter._case`. In order, evaluate the eligibility and input refusals, bind admissible and unresolved clauses to the question, verify returned evidence, and assemble the final output. Extract existing branches into functions only where a single responsibility is apparent. Reuse `Registry`, `FactRecord` and the existing status strings. Keep the same precedence for unsupported source, institution scope, award, question and evidence. Retain the current cutoff visibility invariant, observation-sensitivity redaction, sorted IDs and qualifier order. No new registry, protocol, or plugin system is required.

Run `python3 -B -m unittest discover -s tests`, `python3 -B showcase/export.py --check` and the exact synthetic adapter differential before and after. Include rejected cases and permitted outputs of every sampled source/cutoff combination. Compare exceptions, controlling and context IDs, statuses, qualifiers, output fields and exact serialized details where the API exposes them. Report old and new CC per touched function, checking new helpers, and product LOC at the same scope. Start the next highest product hotspot only after this slice passes.
