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
