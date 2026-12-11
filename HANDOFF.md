# Handoff (Claude lead, v5) — branch `claude/v5-transfer`, local only

Nothing has been pushed, merged, deployed or published. No credentials in this repo.

## What exists
- **Product**: `audit/` (static page, opens file:// or any static host). 0-click FSCJ → UF Warrington audit, 5 colleges × UF/USF, 1–8 course entry, presets, "Or just ask" box (`audit/ask.js`, deterministic, no model call).
- **Data**: `data/equivalency/**` (USF lookup ingests, UF Warrington matrix, statewide-numbering rule rows for UF and USF programs), `data/requirements/*.json`, `data/courses/*`. Build: `python3 scripts/build_audit_data.py`; check: `python3 scripts/validate_data.py` (1,687 distinct direct mappings; every row has an https source URL and observed date).
- **Tests**: `node --test audit/engine.test.cjs`, `node audit/browser.test.cjs` (Playwright via `.github/ci/browser`, system Chrome), `node eval/run_eval.cjs <questions.json> [--gate]`.

## Evidence (measured, see `eval/RESULTS.md`)
Four blind-authored question sets, each frozen in git before its first run. First untouched runs: covered exact 60.0% → 76.4% → 90.6% → 74.2%; abstention 84.6% / 87.5% / 77.1% / 81.7%; each had wrong affirmatives (4/4/9/7) that were fixed generically afterwards. After fixes the same files score 91–100%, but those are development numbers, not holdout numbers. **No untouched set has passed the gate yet.**

## Open items
1. A fifth untouched set (authored by a model that has not seen the router) is needed for a clean gate result. 
2. Non-existent course codes: waiting on `data/courses/college-catalog-codes.json` (catalog code lists) to separate "not listed" from "unknown course".
3. Frozen 57-question Colab study (`handoff/gpt-transfer-audit` tooling): not run. The one Colab slot is held by another assignment (not ours); the earlier attempt timed out waiting for it (`~/.t3/swarm/transfer-colab/frozen57-attempt.json`). Needs a free slot or Paapa's decision.
4. Cross-family blind reviewer: Gemini quota exhausted until ~Dec 13; GPT/Codex not used (needs Paapa's OK). Same-family review would not count as sign-off.
5. Merge / push / Pages deploy: awaiting Paapa.

## Known data limits
Credit-hour gaps only for catalog-verified sending credits (125 of 151 checked). Miami Dade catalog was unreachable for credits. UCF is not covered. Numbering-rule rows are flagged inferred where a "C" suffix or lab pairing was assumed.
