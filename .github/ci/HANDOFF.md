# Task 7 CI and licensing handoff

Base revision `7011741f075619f3bf93a84e316aaa1a671225cf`. The workflows are local definitions. Verification is manual or called by the Pages workflow. The Pages dispatch requires the approval checkbox, repository variable `ENABLE_PAGES_DEPLOY=true`, and the default branch. Verification must pass before packaging. The deploy job uses the `github-pages` environment. Before any authorized hosted deployment, configure that environment for the default branch and required review where available, and select GitHub Actions as the Pages source. Review Dependabot activation separately. Local MIT attribution follows the overnight ruling and is provisional pending owner confirmation. CODEOWNERS awaits a verified ownership handle.

## Local checks

- `python3 -B -m unittest discover -s tests` passed 259 tests on Python 3.13.5.
- `python3 -B .github/ci/coverage.py` passed all 259 tests and traced 2,465 of 2,855 product lines on Python 3.13.5. The same command with `/usr/local/bin/python3` passed all 259 and traced 2,466 of 2,855 on Python 3.11.0. Logs are under `build/ci/coverage-final-*.log`. This is in-process Python line coverage. Child processes, branch coverage, and browser activity are outside the instrumentation.
- `python3 -B .github/ci/check_pins.py` confirmed nine historical commit pins in HEAD history. `python3 -B scripts/replay_historical.py > build/ci/replay.json` matched nine historical outputs. These are revealed fixture replays.
- `python3 -B showcase/export.py --check` and `node showcase/test.mjs` passed on Python 3.13.5 and Node 23.6.1.
- The two Flake8 commands and the Black command in `verify.yml` passed locally with Flake8 7.1.1 and Black 24.10.0. Formatting is scoped to the new CI Python.
- The workflow's mypy 1.14.1 command exited 1 on the base and the slice. It reported assignment diagnostics at `typed_policy.py` lines 247, 248, 269, 281, 603, and 612, plus an unannotated cache at line 559. The workflow blocks on these errors.
- PyYAML 6.0.2 parsed workflow and template YAML with duplicate-key rejection. Local assertions checked trigger shape, pin-fetch depth, permission and job dependencies. Bash parsed the workflow run snippets and the Pages packager. `bash .github/ci/package_pages.sh` produced the four expected identical showcase assets, the license, and `.nojekyll` under `build/pages.*`.
- `actionlint` and `act` were unavailable. Actions semantic lint, local Actions workflow execution, hosted CI, and deployment remain unverified.

## Integration

Task 6 must supply the real Chromium runner. The current contract invokes `node showcase/browser.test.mjs` from the repository root with `PLAYWRIGHT_MODULE` and `AXE_CORE_PATH` pointing to the pinned installed files. The runner should default to Playwright's Chromium on hosted CI, use `file://`, and return nonzero for interaction or axe failures. Align the workflow with Task 6's actual entry point and dependency interface when landing that lane. This slice verified the Node smoke locally. Browser execution, axe, and real-browser JavaScript coverage remain open here.

The current historical inventory classifies code suffixes under `.github/ci/` as product. Exclude CI tooling and browser test code from the next measured product size report. The next integration gate is to resolve existing type diagnostics, connect the real browser runner, and re-run local checks at the assembled revision.
