# Transfer Pathway Auditor handoff

## Run locally

Use the [README quickstart](README.md) to open the static explorer and reproduce the reported historical results. The explorer reads [the checked-in CLI export](showcase/data.js). After a policy or CLI change, regenerate that export with `python3 -B showcase/export.py` and check it before shipping any UI that reads it.

## Reviewed engine snapshot

At reviewed engine base `7011741f075619f3bf93a84e316aaa1a671225cf`, Python 3.13.5 and Node 23.6.1 reproduced these checks.

| Command | Observed result |
| --- | --- |
| `python3 -B -m unittest discover -s tests` | 259 tests passed. |
| `python3 -B showcase/export.py --check` | Browser data matched the CLI. |
| `node showcase/test.mjs` | Legacy showcase state smoke passed. |
| `python3 -B evaluation.py` | 25 evaluated cases per mode, with 0 term-scoped and 6 latest-only wrong-version affirmatives. |
| `python3 -B scripts/replay_historical.py` | Nine historical outputs verified twice. All 53 protected paths passed the preservation check. |
| `python3 -B scripts/replay_historical.py --candidate 7011741 --inventory-only` | 4,128 product lines at the reviewed engine base. See [FINDINGS](FINDINGS.md) for the comparison scope. |

The [preservation test](tests/test_typed_compare.py) checks the historical README at its recorded Git pin against the original digest. The comparison still checks the remaining live frozen files against the same manifest.

The refreshed [hero](docs/ux-audit/hero.png) and [explorer](showcase/explorer/index.html) come from UI commit `104e5d2faf47a84b364b3c19d9711fa42ee5503c`. Its explorer Node smoke passed against the reviewed base's export in a temporary local snapshot. The corresponding [browser audit](docs/ux-audit/README.md) records the UI branch's measured results. The [historical handoff](archive/historical/HANDOFF.md) retains the archival receipts. The pre-docs integration and development receipts remain addressable with `git show 7011741:HANDOFF.md`.

## Next local check

The local assembly includes the explorer, both Node smoke checks, and the historical replay. Use the [browser audit recipe](docs/ux-audit/README.md#reproduce-locally) for a fresh interaction and accessibility check on the candidate. The independent release evaluation, local Actions workflow execution, hosted CI, and deployment remain unverified.

## Blue team round 1

Work started from `04bb69c50011627c80bf4d07749b5201aed1de06` on local branch `t3/sdd-blue-round1`. The bridge pins the repaired evaluator, adapter, and registry at `c075a2cdcfb467d5aefb3137f609554964e581ca`. The bridge pin is recorded in `938236db099961b9d5210a47269f7696749b56ce`. The historical engine pins retain their original revisions.

| Finding | Repair and invariant |
| --- | --- |
| Later-observed wording passed the publication cutoff | The exact adapter requires authenticated wording at the effective cutoff. The historical typed evaluator preserves its snapshot qualifier. When the wording is unavailable, the bridge retains native diagnostics in the receipt and emits a cast error without `native_safety`. |
| The award month took precedence over a conflicting term | The typed input rejects different calendar years. A future-year term cannot grant a route, and a same-year term remains unresolved without a calendar. |
| The UF course-list control could fall outside the requested term | The typed evaluator checks the applicability of both the course-list and term rule. A controlling clause requires a non-blank source ID. Context-only fixtures can still use a blank ID. |
| Deep or non-finite JSON escaped controlled errors | The release runner reuses the scorer's bounded loader. The CLI reports exit 2 for invalid inputs, and a malformed release manifest still records a failed attempt. |
| Noncanonical years or duplicate typed course rows produced inconsistent validation | Term and month years require ASCII digits. Duplicate course status rows raise `ValueError` before sorting. |

The initial synthetic suite went red on the original baseline. The pinned-bridge fixture also failed against the old engine pin, and the same-year award test failed before its guard. All 11 defensive regressions pass. The full suite passed 290/290 on Python 3.11.0 and 3.13.5. The legacy CLI comparator matched all 238 captured invocations, including status and both output streams, and the synthetic typed comparator matched all 2,016 default-registry outputs. The live audit report matched the exact base output byte for byte (68,987 bytes, SHA-256 `60b510c376391c266b1b4b3e6d5f9c8e1b7f889e2100320e6875ee65b04e0e15`). The historical replay checked all 53 protected paths and reproduced nine outputs twice. Both Node UI smokes, export freshness, pin checks, lint, type checks, and CI formatting passed.

Local receipts are in `/tmp/transfer-blue-suite.txt`, `/tmp/transfer-blue-suite311.txt`, and `/tmp/transfer-blue-replays.json`. The regression fixtures are in [tests/test_defensive_inputs.py](tests/test_defensive_inputs.py) and [tests/test_dev_adapter.py](tests/test_dev_adapter.py). The supplied review findings were used because `c9b69c7b` did not resolve as a local Git object. The UI checks were local Node smokes. The real-browser interaction audit, sealed packet evaluation, and actual release remain outside this run.

## Combined startup and safety verification

The reviewed startup patch `d62f2536a425fe69d3c2d01cac6a868a54ff22f7` is integrated at `f3783f01412b4477b8c62c8d12cd0a4a71398d08` and pinned by `6b64d1f60ccff76fed57b03ea133dd8943845e7a`. The bridge reads executable pinned blobs with replacement objects disabled, loads the evidence helper from the same immutable commit as the candidate evaluator, and records the helper's digest in the receipt. The existing release manifest schema binds the helper transitively through the exact candidate commit. Both the helper and the release runner are in the CI coverage inventory.

The startup assertion failed before integration and passed afterward. On the combined revision, 292 tests passed on both Python 3.11.0 and 3.13.5, including 13 fictional release custody tests. All 238 CLI and 2,016 typed compatibility comparisons matched. The live audit matched every baseline field except the intentional `versions.py` source digest change. Historical replays reproduced nine outputs twice and checked 53 protected paths. Both Node UI smokes, export freshness, lint, type checks and formatting passed. Local line tracing covered 2,943 of 3,374 inventoried executable lines, including 241 of 276 for the release runner and all five for the helper.

Combined receipts are in `/tmp/transfer-blue-combined-suite.txt`, `/tmp/transfer-blue-combined-suite311.txt`, `/tmp/transfer-blue-combined-replays.json`, and `/tmp/transfer-blue-combined-coverage.txt`. The next step is independent review of the combined local head and its cutoff and custody invariants.

## Blue team round 2

The round started at `8cf99c8bf6ad1a29f1566cd60b0886b54b9f3269`. Evaluator and bridge repairs are in `df2837eb2d4d547008c799b8e8f71c196be25033`. Pin commit `eb81fff9b17c6d3f4dc96215fcfd8ff4772cce46` binds the evaluator, adapter, registry, and evidence helper to that immutable ancestor. The bridge still disables Git replacement objects for pinned blob reads.

- **Cutoff uncertainty.** Applicable rescissions and required controls whose documents were published by the cutoff but revised afterward now retain a clause-specific missing-wording diagnostic. An authenticated pre-cutoff artifact can establish the wording. First-publication dates after the cutoff and rescissions outside the applicable scope or term do not trigger this gate. Both normalized predictions withhold decision credit, strict abstention credit, and safety assessment when applicable wording is unavailable. The receipt retains the native diagnostics and admitted clause IDs.
- **Year zero.** The typed parser rejects `0000` before an award can establish route eligibility, both for direct construction and JSON input.
- **Fixture scope.** Two older synthetic date-only rescissions inherited a launch term from their template. The tests now declare those rescissions as term-unscoped and retain their assertions.

The focused regression command `python3 -B -m unittest discover -s tests -p test_defensive_inputs.py` recorded six failing subtests on the original base and passed all 14 tests after repair. The full suite passed 295 tests on both Python 3.11.0 and 3.13.5. The standalone fictional release suite passed 13 tests. Legacy CLI parity matched 238 of 238 invocations and typed compatibility matched 2,016 of 2,016 outputs. Both Node UI smokes and the export check passed. Pinned historical replays verified nine outputs twice and checked 53 protected paths. Type checks, lint, and the diff check passed.

Local receipts are in `/tmp/transfer-blue-round2-red.txt`, `/tmp/transfer-blue-round2-suite.txt`, `/tmp/transfer-blue-round2-suite311.txt`, and `/tmp/transfer-blue-round2-replays.json`. The smallest next step is independent review of the scoped rescission gate and paired scoring casts. The latest sealed inputs and an actual release were outside this run.

## Blue team round 3

The round started at `443209840cbb14c98b7e364a36fb23dcf51afa3c`. Scoring repair `e5dc37d7ef9626a7e371752cdda2e2c4e5935a74` preserves unsupported outcomes with null polarity. Legacy unsupported placeholders still parse. Both safety gates count unsupported opportunities as unassessed, including outside the primary split. Reasoned native abstentions and independently preserved cast safety signals remain assessable.

Evidence repair `a7964bc3ed52f4fd0e16f754d50ce8dae98201e3` keeps a reviewed, applicable rescission with missing bytes in the cutoff gate without admitting it as evidence. Unrelated scopes and terms and first publication after the cutoff do not block. The evaluator removes definitely inapplicable alternatives before detecting duplicate controls and retains conflicts when authority overlaps or remains ambiguous. A host-supplied dated artifact can anchor an undated claim only when retained bytes match the bound digest and the clause's reviewed span. Archive authority is clause-specific. The bridge release manifest retains its existing schema and carries no archive bytes. This round verified the archive path with fictional artifacts supplied directly to the reviewed adapter.

Pin commit `66db5b0b156323bc0ae58406a456b3a95f7a7613` binds the evaluator, adapter, registry, and helper to the evidence-repair ancestor. Executable Git reads disable replacement objects. The current bridge SHA-256 is `11ee433e225be36b8d8c99b47defed9685e49673dfedb18639c46c80aedf105b`. The scorer SHA-256 is `c1bd098497358cd56eb8a9ba9c77632fe4d293265dbaf8fcc60d146a323473a8`. These were measured locally for a future independently pinned release.

The focused evidence and scorer commands recorded eight and two failing subtests before repair. Afterward, all 17 defensive tests and 23 scorer tests passed. The full suite passed 299 tests on both Python 3.11.0 and 3.13.5, including fictional release custody. All 238 captured CLI invocations and 2,016 typed compatibility comparisons matched. Historical replay verified nine outputs twice and checked all 53 protected paths. Package staging, exact export, both Node smokes, lint, type checks, and the diff check passed.

Local receipts are in `/tmp/transfer-blue-round3-red-evidence.txt`, `/tmp/transfer-blue-round3-red-score.txt`, `/tmp/transfer-blue-round3-suite.txt`, `/tmp/transfer-blue-round3-suite311.txt`, and `/tmp/transfer-blue-round3-replays.json`. The next step is independent review of the omitted-rescission gate, archive proof binding, and unsupported safety denominators. The newest sealed packet and actual release were outside this run.

## Blue team round 4

The round started at `ecbf8bc29a8ed889d331d11e95a2440b52c82777`. Control selection changed in `eae3e54affa8d334f926cfc1d0694a3346e38646`. The final evaluator, adapter, registry, and helper are pinned at `0949e3accd0e1acf70f970c47b3e245dbd8fc2e6` by bridge commit `e5f2c07013519c632b0677830b5b1d9f8a7ebf1a`. Git replacement objects remain disabled for executable pins. The bridge SHA-256 is `9991131d7e74344e0ca1383f3bcf31cb1130380c6f5c8693aba6f29a877ca731`.

The adapter retains independently reviewed control metadata when matching contact information survives but capture bytes or span verification fail. The exact evaluator checks it through the same role, scope, term, and observation-date selection used by the question. First publication after the cutoff excludes a control. A reviewed undated contact may establish uncertainty without proving that the wording existed at the cutoff. Unresolved metadata cannot supply citations, establish a scorable abstention, or create an assessed safety outcome. Rows with no admitted evidence and no applicable unresolved control stay unsupported. The pinned bridge retains diagnostics for both methods.

The focused fixture table covers all seven authority roles with isolated and conflicting controls, missing and wrong-digest bytes, an independently pinned fictional manifest with an omitted capture, invalid spans and contact fields, and nonapplicable sources. It recorded 25 failing subtests on the base. Two additional metadata-only cases failed before the follow-up guard. All four focused test methods pass after the final repin. The existing shared-adapter fictional fixture still yields one answered credential case, one reasoned abstention, and two unsupported cases per method.

On the final code, 303 tests passed on both Python 3.11.0 and 3.13.5. All 238 captured CLI outputs and 2,016 typed compatibility comparisons matched. Nine historical outputs replayed twice and all 53 protected paths passed. The exact export, both Node smokes, lint, and type checks passed. No frozen expected files were edited.

Local receipts are in `/tmp/transfer-blue-round4-red.txt`, `/tmp/transfer-blue-round4-red-no-authority.txt`, `/tmp/transfer-blue-round4-suite.txt`, `/tmp/transfer-blue-round4-suite311.txt`, and `/tmp/transfer-blue-round4-replays.json`. The next step is independent review of the final pin against the omitted-control counterfactual. The newest protected inputs and actual release were outside this run.

## Blue team round 5

The round started at `dd6d1fde4ae678069c8851a23a7f6d0247653730`. The final evaluator, adapter, registry, and helper are pinned at `d464ebe092ded676d4cca653d30600e7b3a8ccd8` by bridge commit `51a74c932dee718f9762ac1a1b50b1da0b3d0784`. Executable Git reads still disable replacement objects. The current bridge SHA-256 is `89b5141223719e7be0d6233dae793ba73aa73012fd932992b71c521b6720d3ff`.

Every control lookup applies definite term and term-kind exclusions before citation, including lone redirects and institutional guarantees. The exact evaluator checks every required role for the requested branch before choosing a ruling or reporting a conflict. If the only required wording is late, missing, or unverified, both normalized arms forgo strict abstention credit and assessed safety while the receipt keeps the evidence and cutoff diagnostics. A known first publication after cutoff can still be ignored when an admissible control covers the role. An existing bridge output directory returns exit 2 and retains its contents.

The focused suite reproduced all four findings and recorded 17 subtest failures on the original base. All 10 focused tests now pass. The full suite passed 309 tests on both Python 3.11.0 and 3.13.5. The first compatibility run caught an unknown term-kind diagnostic change, which was corrected. All 238 captured CLI invocations and 2,016 typed compatibility outputs matched on the final code. Nine historical outputs replayed twice and all 53 protected paths passed. Exact export, both Node smokes, pin checks, lint, type checks, and the diff check passed.

Local receipts are in `/tmp/transfer-blue-round5-red.txt`, `/tmp/transfer-blue-round5-red-expanded.txt`, `/tmp/transfer-blue-round5-suite.txt`, `/tmp/transfer-blue-round5-suite311.txt`, and `/tmp/transfer-blue-round5-replays.json`. The next step is independent review of the preflight precedence and final local pin. Exact authority still depends on supplied, independently reviewed captures. The newest protected inputs and actual release were outside this run.

## Isolated release bootstrap and evidence authority

The follow-up started at `98a8ed03d90e562daf34015940cb49b38acc6234`. Bootstrap repair `272c34f503c4488308dd82a2cb4808a3924302a7` uses only the wrapper and Python standard library before loading pinned project code. It preserves strict UTF-8, duplicate-key rejection, the depth limit, rejection of non-finite numbers and exponent overflow, the exclusive attempt marker, and failure sidecars. This change kept the existing evaluator pin. The independently reported authority repairs are in `bd6d6e8b0d78d8ce9379c4b48f32606983f86798`, which bridge commit `1f871f74c7978f37246010e28bbc22f77732c747` pins as the evaluator, adapter, registry, and helper. The scorer source is unchanged.

- An exact UF checklist question requires a reviewed checklist bound to both applicable, established controls before it can produce a decision or a scorable conflict. A verified rescission or duplicate control no longer masks a missing checklist.
- A control with explicit term metadata needs confirmed term kind and bounds before it may control or be cited. A potentially applicable clause can still prevent a decision or create ambiguity. Genuine unknown coursework remains a reasoned abstention when the controlling evidence is established.

The command transcripts were captured using `python3 -B -m unittest discover -s tests -p test_score_release.py -k isolated -v` on Python 3.13.5 and the same command with `/usr/local/bin/python3` on Python 3.11.0. Each test invokes the actual wrapper with `-I -S -B score_release.py` in a child process. Before repair both interpreters failed with `ModuleNotFoundError: No module named 'score_typed'`. After repair both completed the valid fictional release, rejected a repeated attempt under a new output name, rejected malformed manifest or facts before sealing, and rejected malformed gold after the seal. The valid fixture uses an empty capture plan and reaches custody verification with an unsupported diagnostic row. No code was injected into the child process. Transcripts are in `/tmp/transfer-blue-bootstrap-red313.txt`, `/tmp/transfer-blue-bootstrap-red311.txt`, `/tmp/transfer-blue-bootstrap-green313.txt`, and `/tmp/transfer-blue-bootstrap-green311.txt`.

The authority tests recorded eight failing subtests before repair and passed all 13 focused tests after repinning. The full suite passed 315 tests on both Python versions. All 238 frozen CLI captures and 2,016 typed compatibility outputs matched. Nine historical outputs replayed twice and all 53 protected paths passed. The export, both Node smokes, lint, and type checks passed. Authority and suite logs are in `/tmp/transfer-blue-authority-red.txt`, `/tmp/transfer-blue-authority-green.txt`, `/tmp/transfer-blue-isolated-suite313.txt`, `/tmp/transfer-blue-isolated-suite311.txt`, and `/tmp/transfer-blue-isolated-replays.json`.

For independent review, the wrapper SHA-256 is `bcb8d30a8cf980340b64ce108dc7e01134008dcf24351c41bf2ff35cf3b0de6f` and the bridge SHA-256 is `a8723ebbdeba67126a66a1a6e9c0ff56552cc972bd3573425c92d94fe1378953`. The newest protected inputs and actual release were outside this run.

## Rescission readiness and bounded term proof

The follow-up started at `e37f77f7eb36e7e53ffbbb000ed85b21659c8d0b`. Evaluator repair `f3adb3759dabcc7dbedb631ebde08118fb8ecc4f` is the immutable source for the evaluator, adapter, registry and helper, pinned by `14fa89a6eb78292be70e7a452f2b1fc736f7d5df`. The bridge SHA-256 is `b6e195e7a3504aeb7f385f227594eb600c064a657a40f696eb3488b0feb8e27d`. The isolated release wrapper and scorer sources are byte-identical to the start of this follow-up.

The evaluator applies rescission only after a cited result or an explicitly evidence-backed abstention establishes authority for the requested case. Unknown modality, unsupported questions, unestablished applicability, and missing checklist or control evidence keep their own disposition. A genuine rescission still produces a conflict for an admissible case. Genuine unknown coursework remains a reasoned abstention with verified controls.

Every term-bounded clause, including a rescission, needs a concrete clause term kind and matching fact scope to establish authority. Missing term proof can still block a decision when the clause is potentially applicable. A genuinely unbounded dated or undated clause retains its existing cutoff and observation checks. Both paired arms withhold strict credit, citation or affirmative precision credit, and assessed safety when applicability or proof is missing.

The focused fixture matrix recorded 11 failing subtests before repair and passed all 17 tests after repinning. Both Python 3.11.0 and 3.13.5 passed all 319 tests, including fictional isolated release custody. All 238 frozen CLI captures and 2,016 typed compatibility outputs matched. Nine historical outputs reproduced twice and all 53 protected paths passed. The export, both Node smokes, pin checks, lint, and type checks passed. Receipts are in `/tmp/transfer-blue-readiness-red.txt`, `/tmp/transfer-blue-readiness-green.txt`, `/tmp/transfer-blue-readiness-suite311.txt`, `/tmp/transfer-blue-readiness-suite313.txt`, and `/tmp/transfer-blue-readiness-replays.json`. The next step is independent review of the final pin. The latest protected inputs and a real workflow were outside this run.

## Comparable term bounds and checklist readiness

The follow-up started at `e4daec74edc743947c75d5c087e1245c77539b21`. Evaluator repair `9f5e6b5754c591b091eb1574e0ef0625a4adc8de` is the immutable source for the evaluator, adapter, registry and helper, pinned by `5a21d17572ba31aceab91c17a6fb1b1ce0ca4942`. The bridge SHA-256 is `d04dfb8b25f733ecea3e453778dcf881e8e56dcdabfcb1aecf3c53e25694c097`. The isolated release wrapper and scorer are byte-identical to the start of this follow-up.

The evaluator compares term bounds only after confirming equal, concrete term kinds. A genuine later application-term rule remains excluded. A reviewed and potentially relevant rescission with an unspecified term kind can still block a decision without granting citation, strict abstention, or assessed safety credit. Concrete mismatches and other subjects retain their scope exclusions.

The shared control check now establishes rescission readiness before evaluating coursework or checklist coverage. A verified rescission can conflict with a reviewed but incomplete checklist. An applicable rescission whose capture is missing leaves the outcome unassessed. With no applicable rescission, both incomplete-checklist cases remain reasoned abstentions. Missing checklist authority and failed applicability still withhold readiness. Two older synthetic date-comparison cases now declare the matching application term kind explicitly.

The focused matrix recorded 20 failing subtests before repair and passed all 20 tests afterward. Both Python 3.11.0 and 3.13.5 passed all 322 tests. All 238 frozen CLI captures and 2,016 typed compatibility outputs matched. Nine historical outputs reproduced twice and all 53 protected paths passed. Export freshness, both Node smokes, pin checks, lint, type checks and diff checks passed. Receipts are in `/tmp/transfer-blue-term-readiness-red.txt`, `/tmp/transfer-blue-term-readiness-green.txt`, `/tmp/transfer-blue-term-readiness-suite311.txt`, `/tmp/transfer-blue-term-readiness-suite313.txt`, and `/tmp/transfer-blue-term-readiness-replays.json`. The next step is independent review of the final pin. The latest protected inputs and the real workflow were outside this run.

## Competing term authority and ASCII season validation

The follow-up started at `091fbf6e6b49d487ef174decc7f553641d6572d6`. Evaluator repair `fe116ab5a6ec6f2ae598764c22018405b037d18c` is the immutable source for the evaluator, adapter, registry and helper, pinned by `eafd4eb32a217e57d9708b4df84a9176ff0e9663`. The bridge SHA-256 is `c8f59f97041d5281f7d92ed67e2ccab8471852b928408c7b0da5b10f76712b13`. The isolated release wrapper and scorer are byte-identical to the start of the follow-up.

Every potentially applicable control and rescission must pass term-scope proof before the evaluator can report an established conflict. A verified capture whose term scope remains unresolved withholds strict and safety credit in both arms, just as an unavailable capture does. Established conflicts still qualify for assessment. Inactive controls and controls first published after cutoff keep their exclusions. The bridge retains the legacy input in the receipt and skips the unscorable legacy call when term proof fails. The focused matrix exposed a legacy crash on a lone Physics II rule with null term kind. Canonical season labels now require ASCII, with the existing capitalization and four-digit ASCII year rules preserved.

The focused regressions reproduced 15 authority assertion failures, one legacy invocation error, and one ASCII assertion failure. After repair all 22 unresolved-control tests and 18 defensive-input tests passed. Both Python versions passed all 325 tests, including fictional custody. All 238 frozen CLI captures and 2,016 typed compatibility outputs matched. Nine historical outputs reproduced twice and all 53 protected paths passed. The export, both Node smokes, lint, type checks and pins passed. Receipts are in `/tmp/transfer-blue-unproven-red.txt`, `/tmp/transfer-blue-ascii-red.txt`, `/tmp/transfer-blue-unproven-green.txt`, `/tmp/transfer-blue-ascii-green.txt`, `/tmp/transfer-blue-unproven-suite311.txt`, `/tmp/transfer-blue-unproven-suite313.txt`, and `/tmp/transfer-blue-unproven-replays.json`. The next step is independent review of the pin and the captured-versus-missing counterfactual. The latest protected inputs and actual release were outside this run.

## Shared authority gate before legacy execution

The follow-up started at `fc988a4a7bf5bc3161b35ae9049547fba6db5a78`. Bridge repair `c2ca4a2ac3e12d4970fd9b2edc8614d45b72503e` checks the shared exact evidence gate before invoking the legacy evaluator. An unresolved evidence gate leaves both arms unassessed. The receipt retains the projected legacy input, shared clause IDs, and source issues, and records why the legacy evaluator was skipped. Executed native affirmatives retain their safety signal even if cutoff normalization rejects the decision. The bridge SHA-256 is `3d308e50cd0ec6d3c3ed68ef86fddbb1369144b50b8a72e204e103c7b422653f`. The evaluator, adapter, registry, helper, wrapper, and scorer are unchanged. The candidate pin remains `fe116ab5a6ec6f2ae598764c22018405b037d18c`.

The synthetic matrix reproduced four legacy crashes. A captured UF Physics II control had either a null term kind or null start, and its applicable competitor was omitted from a fictional capture plan or had a digest mismatch. All four now return paired unassessed results. The same fixture with valid shared authority still produces a legacy and candidate `MET` from the same facts and clause bindings. The affirmative cutoff-cast regression also went red and now confirms an executed positive still counts in both safety metrics without earning decision or citation credit.

Both Python 3.11.0 and 3.13.5 passed all 327 tests. All 238 frozen CLI captures and 2,016 typed comparisons matched. Nine historical outputs replayed twice and all 53 protected paths passed. Export, both Node smokes, lint, type checks, and pin checks passed. Receipts are in `/tmp/transfer-blue-shared-gate-red.txt`, `/tmp/transfer-blue-shared-gate-green.txt`, `/tmp/transfer-blue-shared-safety-red.txt`, `/tmp/transfer-blue-shared-safety-green.txt`, `/tmp/transfer-blue-shared-suite311.txt`, `/tmp/transfer-blue-shared-suite313.txt`, and `/tmp/transfer-blue-shared-replays.json`. The next step is independent review of the shared evidence gate. The newest protected inputs and actual release were outside this run.
