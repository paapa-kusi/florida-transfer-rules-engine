# Transfer Pathway Auditor handoff

## Run locally

Use the [README quickstart](README.md) to open the static explorer and reproduce the reported historical results. The explorer reads [the checked-in CLI export](showcase/data.js). After a policy or CLI change, regenerate that export with `python3 -B showcase/export.py` and check it before shipping any UI that reads it.

## Verification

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

Integrate the explorer and UX audit asset paths from the refreshed UI commit alongside these docs on the reviewed engine base. Confirm the README's relative paths resolve, then run the full checks and `node showcase/explorer/test.mjs` on the combined candidate. Integration reported a passing local CI run in a separate overlay. Hosted CI status is unverified. Browser verification on the combined candidate and the final independently scored evaluation remain pending. Keep the historical archive and its pinned fixture receipts intact during integration.
