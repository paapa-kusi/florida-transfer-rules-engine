# Transfer Pathway Auditor handoff

The multi-school audit is implemented and independently approved at `3a9496b72cb0556b3525edcf5c3faad703df1f84`. This local handoff adds no product changes. Merge and deployment require Paapa's approval.

## Verified product

- The root page opens on the FSCJ → UF accounting match and cites the 3-credit versus 4-credit catalog listings. The audit handles the Broward bundle, scoped CISE physics requirements, explicit USF denials, and unsupported terms.
- The snapshot contains 2,419 distinct published matches, 1,362 explicit denials, and four rule-derived matches. See [source coverage and receipts](data/transfer/README.md).
- The packaged regression deck scored 79/79 covered, 26/26 unsupported, and 0/105 wrong-version affirmatives. The first replay was 71/79 before admitting the full USF nursing capture. Nine engine tests and 14 browser tests passed. Python 3.11 and 3.13 each passed 292 tests; nine historical replays and 53 protected paths verified.
- The final reviewer confirmed ten course entries, preserved all 9,660 suggestion prefix results, and approved the exact product pin. Measured submit-to-DOM was 4.5–6.8 ms. Cold first paint was 136–220 ms. Product LOC grew from 6,070 to 6,865, with maximum CC 10. The archive branch `archive/pre-multi-school-2026-12-11` preserves files removed from the active checkout.

Build and verify from this checkout:

```sh
stage=$(bash .github/ci/package_pages.sh)
python3 -B scripts/import_transfer_sources.py --check
node scripts/check_transfer_audits.cjs "$stage"
node --test tests/audit-engine.test.cjs
```

Local receipts are in `build/product/multi-school/`: `final-referee.json`, `cold-course-entries-optimized.json`, `cold-browser-optimized.json`, `product-budget-release.json`, and the screenshot files.

## Frozen 57-question study

The approved execution pin is `3c7a088405e4048647c5699ca07db753dc75cb79` on local branch `research/fresh-eval-integration` at `/private/tmp/transfer-eval-integration.7iQhOx/tree`. Keep that exact history. The approval changed only the addendum's status after the reviewer approved `775cde89`. The prepared run is `build/fresh-policy-eval/runs/approved-2026-12-11` in that checkout, with pinned Nomic embeddings and retrieval complete. No frozen model call, prediction seal, label access, or score occurred. The older 96-case attempt is a separate spent release.

1. Check the Colab receipt below and the single-session ledger. T4 setup initially lost the notebook connection, then SSH reached a runtime missing zstd. The operator route now uses official Colab SSH, a digest-checked Ollama distribution, and pinned zstandard extraction. The queued launcher and scheduled follow-up were stopped at handoff.
2. Operator scripts are staged in the experiment checkout's `build/runtime-preflight/` and preserved under [frozen57-tools](handoff/frozen57-tools). Once the Colab slot is free, start `/opt/anaconda3/bin/python3 -u build/runtime-preflight/coordinate.py` from the experiment checkout. It checks the shared lock and existing sessions, and refuses a second attempt if `~/.t3/swarm/transfer-colab/frozen57-attempt.json` exists. The approval receipt and capsule already exist locally. Confirm the caps and keep labels off the runtime.
3. Pull back the status and result archive. If both models completed, run `/opt/anaconda3/bin/python3 -B build/runtime-preflight/blind.py` in that checkout. It checks all draft hashes, replays both gates on those drafts and creates the blind grading queue. Score on the Mac under the frozen human grading protocol. Keep first-pass pattern grades explicitly advisory. Preserve incomplete output and the one-shot marker if a run aborts.

## Colab at handoff
GPT handoff: queue and follow-on stopped, own session absent. Before Current balance: 796.93 compute units | Usage rate: 2.73/hr | Active assignments: 1. After Current balance: 796.93 compute units | Usage rate: 2.73/hr | Active assignments: 1.
