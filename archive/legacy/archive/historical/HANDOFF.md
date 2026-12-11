# Task 5 historical replay

Run `python3 -B scripts/replay_historical.py` from the checkout. The command verifies the protected paths in HEAD and the worktree. It checks both repetitions of each replay against the committed bytes or the recorded evaluator digest, then prints one deterministic JSON receipt with the output hashes and per-file inventory. Use `--candidate FULL_SHA` to verify a committed tree independently of the worktree. The explicit reviewed baseline predates the index, so that invocation uses the anchored local index and verifies the original handoff path at the baseline. Add `--inventory-only` to measure without running the historical commands.

[The archive index](index.json) maps 52 protected paths to SHA-256 hashes at the reviewed baseline `e1bd7bcdcebb1aefa00976331f3867d2f99f4b87`. The index covers the earlier fixtures, labels, predictions, scores, reports, process evidence and replay scripts. A fixed SHA-256 in the runner anchors the entire index, including the mapping for [the archived baseline handoff](baseline-HANDOFF.md). Its bytes match the original baseline `HANDOFF.md` Git blob `79a4a454e851bdb6eb8a1ad5034a8f005869d1dc`. The runner verifies 53 protected candidate paths and checks every protected worktree path component for symlinks. It rejects non-regular Git entries. Active engine sources and registry bytes required by a replay come from their pinned Git objects. A local checkout needs the listed Git objects.

## Replay receipt

The measured candidate was the scorer revision `ef85d56bc5d70c2e9d524e496f6edf9e43d6f8e0`. Two invocations against this same revision produced identical JSON receipts. Each invocation independently ran every output twice in fresh temporary Git archives and matched the committed expected bytes. All 52 protected paths were present and matched. The eight- and seven-case sets are revealed historical fixtures, and the cutoff and reconciliation runs are development evidence.

| Committed output under `docs/` | Git snapshot used | Bytes |
| --- | --- | ---: |
| `florida-typed-holdout-predictions-2026-12-06.json` | `29c712e`, with engine and registry checked against `36b0e93` by the original runner | 47,374 |
| `florida-checklist-fresh-predictions-old-2026-12-06.json` | `bc230ee` runner and facts, `36b0e93` engine and registry | 27,579 |
| `florida-checklist-fresh-predictions-new-2026-12-06.json` | `bc230ee` runner and facts, `8cda7b8` engine and registry | 39,349 |
| `historical-cutoff-checklist-dev-2026-12-06.json` | `8cda7b8` after, `8541833` before as pinned by the original runner | 12,494 |
| `typed-policy-dev-comparison-2026-12-06.json` | `36b0e93` | 70,010 |
| `florida-results-comparison-2026-12-06.json` | `9aca5ff` | 19,192 |
| `florida-typed-holdout-score-2026-12-06.json` | `8541833` | 50,011 |
| `florida-checklist-fresh-score-2026-12-06.json` | `923dbf9` | 53,870 |

The hardened replay also runs the label-free `evaluation.py` from `9aca5ff` twice. Its 68,987 stdout bytes matched each other and the recorded SHA-256 `efa67a7767b0757478f4bf1afd9d5d826c323e9e43d9249fa34be6e469ebce24`. Archive extraction accepts only regular files and directories at relative paths inside each temporary snapshot. The replay and defensive checks ran under Python 3.11.0 and 3.13.5.

The negative checks rejected the older portfolio tree with a missing-path diagnostic, a nonexistent commit with a Git object error, and a deliberately incorrect expected hash with committed-tree and worktree change diagnostics. In a temporary archive of `e1bd7bc`, `python3 -B -m unittest discover -s tests` passed 206 tests, `python3 -B showcase/export.py --check` matched, and `node showcase/test.mjs` passed. Tools used were Git 2.54.0 and Python 3.13.5.

Run `python3 -B -m unittest discover -s tests -p test_historical_replay.py` for the five defensive checks covering dropped index entries, worktree-only index changes, symlinks in the worktree or Git tree, and unsafe tar members.

## Measured source and data size

Physical lines are LF counts from committed UTF-8 blobs, like `wc -l`. Logical bytes are uncompressed blob lengths. The product set includes the legacy CLI, evaluator and engines, the new scorer CLI, and the handwritten showcase and exporter. New source files enter the product total by default, including adapters placed under `scripts/` or `archive/`. The only script exclusions are the enumerated historical tools, this archival runner and the showcase test. The policy total includes all eight tracked policy blobs consumed by the product's audits, demos, evaluation and export. The archive total includes the historical tools and the consolidation plan and rulings within the permitted scope.

| Scope | Baseline files | Candidate files | Baseline bytes | Candidate bytes | Delta bytes |
| --- | ---: | ---: | ---: | ---: | ---: |
| Product | 14 | 15 | 150,043 | 174,538 | +24,495 |
| Policy and registry | 8 | 8 | 29,949 | 29,949 | 0 |
| Product plus policy | 22 | 23 | 179,992 | 204,487 | +24,495 |
| Tests | 11 | 12 | 156,535 | 179,929 | +23,394 |
| Docs and research evidence | 48 | 48 | 992,133 | 954,480 | −37,653 |
| Generated assets | 1 | 1 | 80,080 | 80,080 | 0 |
| In-scope archive | 10 | 12 | 138,852 | 181,379 | +42,527 |
| Other | 1 | 1 | 65 | 65 | 0 |

Product source grew from **2,769 to 3,333 physical lines** (+564). Under the existing benchmark's executable-line method, Python grew from 1,883 to 2,337 lines (+454) and JavaScript measured 327 lines in each revision. A 50% physical reduction against the reviewed baseline requires at most 1,384 lines. The candidate measured here predates adapter integration. The historical timings stay in the original benchmark artifacts.

After adapter integration, rerun the command against the exact integrated commit. Review the per-file inventory against its live entry points and data consumers before reporting the reduction target or proceeding to the coordinator's final evaluation.

The one-off development schema probe is preserved at `a20b9aa:scripts/probe_task4_dev_schema.py`. It requires the two exact local projections from that experiment. Current evaluations use the [synthetic benchmark replay](../../benchmarks/synthetic/RUN.md).
