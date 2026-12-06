# Transfer Pathway Auditor consolidation plan

The Task 1 brief and portfolio operating rules are the governing requirements. The implementation gate is one deterministic typed policy engine with a cached declarative registry, compatible public behavior, one evidence-strict scorer and table command, reproducible historical artifacts, and a local static showcase. The coordinator owns integration, independent reviews, the final workflow authorization check, and any local default-branch change. Each task owner writes only its listed surfaces. The [rulings and conflict scan](RULINGS.md) govern handoffs.

## Baseline measured in the assigned worktree

The assigned branch initially pointed to portfolio tip `848ee7ba16e985e5ea529a098dba5b308cf2444b`. It was clean. A new local branch, `t3/registry-preflight-reviewed`, was created at the requested and verified clean base `ec4eba808d7cc19dc636008860545f430e75984e`. Portfolio is its ancestor by 24 commits. There is no local `main` ref, configured Git remote, tracked workflow, archive, or license at that base. The related follow-up worktree was not used. Git objects for the four historical prediction/cutoff revisions used below are present in the base history.

| Scope | Tracked files | Physical lines |
| --- | ---: | ---: |
| Entire tree | 90 | — |
| Python, JavaScript, HTML, CSS and MJS | 34 | 7,757 |
| Top-level Python including evaluation and scoring | 10 | 2,193 |
| Replay and benchmark scripts under `scripts/` | 8 | 2,435 |
| Handwritten showcase runtime and exporter | 4 | 565 |
| Python tests and Node smoke test | 11 | 2,562 |
| Generated showcase JavaScript | 1 | 2 |

Use `git ls-files | wc -l` and `git ls-files '*.py' '*.js' '*.mjs' '*.html' '*.css' | xargs wc -l` at the clean baseline. The product-code reduction gate uses 2,758 physical lines, defined by the ten top-level Python files and `showcase/{app.js,index.html,styles.css,export.py}`. Count all successor product code, including new active entry points, wherever it lives. Apply the same physical line definition to both revisions using Git blobs (`wc -l` with normalized final newlines). The gate is at most 1,379 lines at parity. Also report executable-line deltas using the benchmark's existing token-counting method and separate archive, test, document, workflow, data and generated asset counts. Historical scripts qualify as archive-only if the live paths do not call them and the pinned replay still runs. Moving active code does not reduce the denominator or the numerator.

### CLI and historical tools

- `app.py` exposes `demo`, `compare`, `florida`, `florida-audit` (program, A.A., as-of, repeatable course grades), `florida-retrieval`, `florida-versions`, `florida-clas-cs` (term and two prerequisite states), `florida-clas-pair` (equivalence), `florida-directconnect` (term, origin, credential), `historical`, and `audit` (date, origin, campus, college, certification, continuity). Inventory help, defaults and malformed cases via `python3 -B app.py --help` and each subcommand's `--help`.
- `evaluation.py` runs label-free or with `--verified-labels PATH`. `showcase/export.py [--check]` writes or checks the offline data asset. `node showcase/test.mjs` is the current DOM/state smoke.
- Eight scripts provide blind-result comparison, typed development comparison, historical cutoff development replay, old holdout prediction and scoring, seven-case checklist prediction and scoring, and a benchmark. Preserve their pinned invocation and record any moved path with its original SHA. The eight-case runner supports `--evaluate`. The seven-case runner requires `--engine-root` and `--revision`. See the commands below.

### Executed checks and replay recipe

Commands use `python3` 3.13.5 and Node 23.6.1. Set shell pipefail for comparisons. Exit zero is required for each comparison.

```sh
python3 -B -m unittest discover -s tests
python3 -B showcase/export.py --check
node showcase/test.mjs
git diff --check
python3 -B evaluation.py | shasum -a 256
python3 -B scripts/typed_policy_compare.py | shasum -a 256
python3 -B scripts/florida_blind_results.py | cmp - docs/florida-results-comparison-2026-12-06.json
python3 -B scripts/score_typed_holdout.py | cmp - docs/florida-typed-holdout-score-2026-12-06.json
python3 -B scripts/score_fresh_checklist.py | cmp - docs/florida-checklist-fresh-score-2026-12-06.json
python3 -B -m unittest discover -s tests -k committed_before_after_report_is_reproducible
```

202 tests passed, export was fresh, the Node smoke passed, the three `cmp` checks passed and the focused cutoff test passed. Evaluation stdout SHA-256 was `efa67a7767b0757478f4bf1afd9d5d826c323e9e43d9249fa34be6e469ebce24`. Typed comparison stdout SHA-256 was `37c583fa0250ea0c02e51f0957b8b73d3011679ca4f0897e3d0c61713717bfdb`. Its committed development fixture records an older evaluator. The existing test compares everything except the two intentional evaluator-file hashes.

For an exact prediction replay, use a new temporary directory and write the pinned files with `git show REF:path` into their original relative paths. Eight-case: extract `typed_policy.py`, `policy/florida-typed-clauses.json`, `scripts/run_typed_holdout.py`, and `docs/florida-typed-holdout-facts-2026-12-06.json` from `29c712e5e4f420f0c911a41cbce6818850edb40a`. Run the extracted script with `--evaluate`, `GIT_DIR` set to the current worktree's absolute Git directory from `git rev-parse --absolute-git-dir`, and `GIT_WORK_TREE` set to that temporary root. Compare against `docs/florida-typed-holdout-predictions-2026-12-06.json`. Seven-case: separately extract engine and registry from `36b0e93e78d33787f131158659f68b8f29bb7cbf` and `8cda7b8828daf7e600d5c3ab89e305b9c1facc18`; run `python3 -B scripts/run_fresh_checklist_facts.py --engine-root TEMP --revision FULL_SHA` for each. Compare against the corresponding `docs/florida-checklist-fresh-predictions-{old,new}-2026-12-06.json`. All three prediction comparisons matched twice. The current-tree eight-case command exits on the pinned engine mismatch. The current-tree historical cutoff script differs from its pinned report on changed controlling citations; the focused test uses pinned `8cda7b8` and compares parsed JSON. Task 5 must add a byte-level replay of that report against the pinned engine and verify the older typed dev report with its recorded engine bytes.

### Local capability probes

- `command -v actionlint act docker` individually found Docker CLI only. No Docker image, daemon or workflow execution was attempted. `python3 -B` finds PyYAML, which can check YAML syntax but cannot validate Actions semantics.
- `command -v`, Node `require.resolve`, and a name-only check of the global npm package root found no Playwright, Playwright Core, Playwright test package, axe-core, axe Playwright adapter, or Lighthouse. No Python Playwright module or standard macOS Playwright browser cache was found. The installed Google Chrome app responds to `--version` with 158.0.8127.108. These checks establish current resolution, with no claim about unrelated global caches.
- `python3 -V` is 3.13.5 and `/usr/local/bin/python3 -V` is 3.11.0. `importlib.util.find_spec` under default Python found pytest, mypy, PyYAML and torch. Coverage, Ruff, mlx_lm and llama_cpp did not resolve. The 3.11 interpreter did not resolve pytest, coverage, Playwright or PyYAML. Node exposes its experimental test coverage flags. Standard-library `trace` and local Node coverage remain options if they actually instrument the product paths.
- `OLLAMA_HOST=127.0.0.1:11434 ollama list` succeeded against the existing local service. The inventory was `qwen3.6:latest` (07d35212591f), `gemma4:latest` (c6eb396dbd59), `qwen2.5-coder:3b` (f72c60cabf62), `llama3.1:8b` (46e0c10c039e) and `qwen2.5:7b` (845dbda0ea48). No inference, pull, installation or network request to another host was performed. A mutable tag and presence in the list do not by themselves establish usable local inference.

## Task 1 — Plan and preflight

Owner is the preflight implementer. Deliver only this plan and `RULINGS.md` in the local commit. Verify the base, baseline, tool inventory, conflict scan and tracked scope before handing the exact diff to a fresh reviewer. Review acceptance is pending until the coordinator obtains it.

## Task 2 — Freeze cases and preserve the baseline

Owner is the fixture and replay author, independent of engine tuning. Depends on Task 1. Own new frozen manifests, inputs and labels under a dedicated fixture directory. Freeze at least 120 systematic fictional cases, proposed 80 development and 40 holdout, before engine or scorer tuning. Record seed or generation recipe, input and label hashes, schema, stable IDs, group split, normalized-fact fingerprints, source receipts and dates, gold status/reason/controls, and rule coverage. Cover temporal edges and dates, rule conflicts/precedence, receiving scope and stage, award state, course alternatives and missingness, unsupported questions, receipt tampering, and empty citation abstentions. Partition by case family or shared template lineage and check both semantic overlap and literal duplicates. Select group sizes and acceptance thresholds before results. Keep holdout expected outputs with the coordinator or independent label author until the engine/scorer freeze. A SHA freeze alone is insufficient if the tuner saw the labels. Existing gold and historical files stay byte-identical. In parallel with fixture preparation, the coordinator may inventory archive paths and prepare a parity command against the reviewed base without changing decision logic.

## Task 3 — Consolidate the typed product engine

Owner is the engine implementer. Depends on Tasks 1 and 2, and owns registry data, its parser/cache, policy evaluation, retrieval interfaces and public compatibility adapters. Reuse `typed_policy.Registry`, `FactRecord`, `Output` and exact-byte memoization. Unify matching, scope/authority, temporal visibility, conflict handling and provenance in this engine. Express synthetic breadth, historical exception, snapshot, term and partner routes through reusable typed operations and data. Keep versions, retrieval and legacy CLI presentation behind adapters where required. Keep deliberately weak comparators explicit and deterministic over the same inputs. Remove duplicate production decision paths only after their adapter parity checks pass; isolate historical engines in Git revision replays. Use no new rule-specific architecture where schema data or an existing operation suffices.

Verify differential parity against the reviewed base for every existing CLI entry point. Exhaust enumerated UF CLAS, DirectConnect, pair settings, and date cutoff boundaries, and use covered grade/missingness and cohort-equivalent custom snapshot cases. Compare exit code and byte-identical stdout/stderr on fixed invocations, controlling IDs and their order, fields, enum labels, source metadata and generated showcase output. For public help that legitimately lists a new command, preserve the existing command help and compare a documented new footer or section. Verify typed status, reason, polarity, time scope, unsupported fields, provenance, qualifiers and context too. Existing gold stays unchanged. Capture explicit review rulings for any requested output changes before accepting them. Add defensive tests for malformed/duplicate schema keys and IDs, cross-scope/cutoff lookups, alternate courses, context-as-authority, same-size restored-mtime replacement, constructor/cache mutation and concurrent reads.

## Task 4 — Generic score and table interface

Owner is the scoring implementer. Depends on the frozen Task 2 manifest and Task 3 output contract. Own `typed_scoring.py`, the new generic score/table entry point and its tests. Read predictions and gold separately. Enforce exact identity and registry/fixture bindings, schema validation, one row per case, deterministic arrangement and exact controlling-clause equality. Expose numerator/denominator and null on zero for all rows and each relevant split or family. Report coverage, decided risk, status and strict citation accuracy, joint exact, unsafe positives against non-positive gold, wrong-version positives, and abstention/unsupported success separately. Retain adapter errors as errors. Count missing and extra controlling IDs, require clean exclusions and report ambiguity or sensitivity separately with an explicit receipt. Verify wrong/hallucinated citation, hash drift, duplicate/missing IDs, empty set, abstention inflation, and denominator tests. Have the score/table command render the same normalized result object in canonical JSON and human-readable tabular form.

## Task 5 — Archive, deterministic replay and benchmark

Owner is the replay and integration implementer. Depends on Tasks 2–4 and owns archive index and replay entry points, replay-only scripts and benchmark evidence. Preserve archived process, historic gold, receipts, inputs, predictions and scores byte-for-byte with original path-to-location/hash map. Use local Git-object snapshots of original engine revisions and their fixture paths. Verify all pinned objects exist at the candidate, with history sufficient for CI and no hidden skip on missing refs. Replay each historic and new deterministic result twice in isolated directories. Compare canonical output bytes with each other and with checked expected artifacts; leave known frozen gold intact.

Only after the Tasks 3–4 candidate is fixed may the coordinator join holdout labels and score it. Preserve the first measurements and reviewed SHA, even if failed. Any changes informed by these rows turn those rows into revealed regressions; a fresh blind claim needs a new group-disjoint freeze. Benchmark pinned revisions with matched interpreter, facts, trial order and warm/cold modes. Use the existing `scripts/benchmark_typed_policy.py --old FULL_SHA --new FULL_SHA --trials 7 --iterations 1100` as the starting harness and adapt its product file inventory before applying the reduction gate. Report counts, spread, units, fixture scope and measured vs estimated fields. Timing is variable and is excluded from byte-for-byte replay claims.

## Task 6 — Static mobile experience and verified coverage

Owner is the showcase implementer. Depends on the Task 3 public/export contract and Task 4 report schema. Own handwritten showcase UI, browser tests and generated export refresh once those interfaces are stable. Preserve `file://` use and keep policy decisions from the Python exporter. Verify mobile and desktop widths, keyboard/focus and accessible names, long citations, evidence/limits, no overflow, and selection changes with real Playwright assertions against the exported site. Record browser/version, test cases, and results. If the required toolchain is missing and cannot be enabled under current authorization, leave the gate open. Record any axe/Lighthouse checks only when the actual tools execute. Establish authoritative coverage by instrumenting live Python and JavaScript entry points with explicit product-path inclusion and real test execution. Report covered/total lines and branch counts where supported. Keep the 50% reduction calculation separate and verify both from manifests and raw outputs. The existing Node smoke supports parity and does not establish real-browser coverage.

## Task 7 — Workflow definitions, license and documentation

Owner is the packaging implementer. Depends on Tasks 5–6 and owns `.github/workflows/`, `LICENSE`, `README.md`, `DESIGN.md` and `FINDINGS.md`. Add workflow definitions for tests, replay, export, browser and coverage checks with clear job failure semantics and reproducible tool versions. Validate syntax locally and use Actions-specific lint only when available. Document the history requirements for pinned objects, replay expectations, decision scope, frozen outcomes, scoped benchmark, limitations and exact verification commands. Use local evidence for portfolio claims. If authorized, available loopback inference may serve only as an optional comparator over the same frozen facts with explicit configuration and provenance. Measure it separately, report failures and uncertainty, and preserve raw outputs if run. If it cannot run with an already present no-charge local toolchain, use deterministic labeling throughout and drop the AI label. Attribute standard MIT text under the license ruling and disclose the choice in handoff.

## Task 8 — Verify the whole candidate and perform the final authorized workflow

Owner is the coordinator. Depends on all previous gates. Re-run the full local suite, compatibility differential, archive/replay and coverage checks. Record candidate SHA, artifacts, current status and independently reviewed findings. Require two consecutive clean independent whole-candidate reviews of the same SHA after fixes, resetting the streak on changes. Confirm the exact authorized one-shot workflow command, its side effects and prerequisite toolchain; run it once at final on the reviewed SHA when available within approvals. Record exact exit, tool version, time, SHA and artifact paths. No remote CI run or deployment can be inferred from local workflows. Establish a new local `main` ref only at the verified final SHA and only if no existing branch or worktree must be moved. Preserve the portfolio ref and all prior worktrees. If a required tool, auth or approval is missing, leave that gate pending and record the specific blocker.
