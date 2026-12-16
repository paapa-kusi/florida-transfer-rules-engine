# Retired one-shot release tooling

The earlier 96-case attempt ended at coursework validation before prediction sealing or gold access. The attempt remains consumed. The current product no longer carries `dev_adapter.py`, `prediction_bridge.py` or `score_release.py`. [Archived outcome](../../archive/overnight/outcome.md) · [Decision record](../adr/0015-retire-spent-release.md)

The [immutable revision](https://github.com/paapa-kusi/florida-transfer-rules-engine/tree/14ec23da688e1609ecc7da4d38cf9264e0e0bee0) preserves the removed code. Its public assertions cover the bridge, adapter, scorer, and one-shot custody mechanics. The retired harness check exports only public code, policy and test files and runs a fixed list of tests in a temporary directory. The check supplies no private release fixture. Native cutoff, term and safety regressions also remain in the current suite. The old development scorer stays callable for the frozen comparison and its latency benchmark.

## Paired verification and product size

| Measure | Before retirement | After retirement |
| --- | ---: | ---: |
| Product files | 32 | 29 |
| Product physical lines | 7,063 | 5,624 |
| Product source bytes | 346,088 | 275,132 |
| Maximum product Python CC | 10 | 10 |
| Maximum product JavaScript CC | 8 | 8 |
| Historical outputs matching pinned bytes | 9/9 | 9/9 |
| UF browser input combinations per viewport | 9/9 | 9/9 |

Product LOC is 11 below the original 5,635-line inventory. The comparison uses the same delivery-path inventory rule and physically removes 1,398 lines of one-shot tooling plus a net 41 lines of redundant student-page presentation. The page retains the real prerequisite, evidence search, course example, and report links. These are exact inventories and exhaustive checks within their stated scope.

The PR #25 Pages deployment served all four student-page assets byte-for-byte from its merged revision. A browser audit of those delivered assets exercised all 27 input-pair and viewport combinations and 18 axe and layout states. The retirement candidate passed the same checks locally, including the missing-citation test.

```sh
python3 -B -m unittest discover -s tests
python3 -B scripts/check_retired_release.py
python3 -B scripts/replay_historical.py
python3 -B scripts/check_product_budget.py
```

This requires a normal Git clone with full history. The historical replay preserves 53 protected paths and runs each pinned output twice.
