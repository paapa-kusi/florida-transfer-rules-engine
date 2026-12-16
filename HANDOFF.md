# Handoff (Claude lead, v5) — branch `claude/v5-unified`

Not merged to `main`, not deployed, not published. No credentials in this repo.

## What exists
- **Product**: `audit/` (static page, opens file:// or any static host). the front door (served at the site root by `.github/ci/package_pages.sh`), using the previous crew's `product/no-click-auditor` page design on this engine and data; 0-click FSCJ → UF Warrington audit, 5 colleges × UF/USF, 1–8 course entry, presets, a narrow "Check one course by name" box (`audit/ask.js`: closed vocabulary, declines everything else; no model call).
- **Data**: `data/equivalency/**` (USF lookup ingests, UF Warrington matrix, statewide-numbering rule rows for UF and USF programs), `data/requirements/*.json`, `data/courses/*` incl. `college-catalog-codes.json` (real course-code lists for all five colleges; see `CATALOG_CODES_NOTES.md`; FSCJ's list is read from inside the catalog's own page, no tokens). Build: `python3 scripts/build_audit_data.py`; check: `python3 scripts/validate_data.py` (21,896 rows, 1,688 distinct direct mappings; every row has an https source URL and observed date).
- **Tests**: `node --test audit/engine.test.cjs`, `node audit/browser.test.cjs` (Playwright via `.github/ci/browser`, system Chrome), `node eval/run_eval.cjs <questions.json> [--gate|--safety-gate]` (CI runs `--safety-gate`: zero wrong affirmatives and zero wrong-version; `--gate` adds 90% covered and fails for the narrow box).

## Evidence (measured, see `eval/RESULTS.md`)
The numbers below describe the earlier free-text router; the narrowed box answers none of those questions (table at the end of `eval/RESULTS.md`). Blind-authored question sets, each frozen in git before its first run. First untouched runs (covered exact / abstention / wrong affirmatives): #1 60.0 / 84.6 / 4, #2 76.4 / 87.5 / 4, #3 90.6 / 77.1 / 9, #4 74.2 / 81.7 / 7, #5 81.7 / 96.6 / 2, #6 93.5 / 96.5 / 2 (no Miami Dade or Santa Fe items), #7 88.2 / 98.3 / 1 (mostly Santa Fe and Miami Dade senders). Each was fixed generically afterwards; the same files then score 94–100%, but those are development numbers, not holdout numbers. **No untouched set has passed the gate yet** (gate: >=90% covered, >=95% abstention, 0 wrong affirmatives, 0 wrong-version).

## Decisions (Paapa, relayed 2026-12-13)
- Gate: accept the measured first-run numbers; no 8th set; do not claim the zero-wrong-affirmative gate.
- UCF left out of the unified front door: the old snapshot has only Valencia->UCF named matches (no program requirements, credit hours, effective dates or denials), and no eval set treats UCF as supported.
- Dropped from the old page: the UF Physics II "Student check" widget (offered "Another Florida school") and the research evidence library. They remain on `product/no-click-auditor`.
- Frozen 57-question study: done by the previous crew; summary and scores in `eval/frozen57/`, comparison in `eval/RESULTS.md` (different task, not a head-to-head).

## Open items
1. Blind Gemini review: #2 and #3 returned NO SIGN-OFF (four blockers each, fixed); #4 died on a network error. After #4 the question box was narrowed to a strict contract (see `eval/RESULTS.md`). Review #5 must sign off before any push.
2. Merge to `main` and Pages deploy: approved by Paapa on 2026-12-15 (relayed), only after a zero-blocker review.

## Known limits
Credit-hour gaps only for catalog-verified sending credits. UCF is not covered. Numbering-rule rows are flagged inferred where a "C" suffix or lab pairing was assumed. The question box declines most free text by design; its accuracy on short questions is not measured on unseen ones. Rebuilds no longer stamp today's date: rule rows keep `RULE_OBSERVED` in `scripts/derive_uf_rule_rows.py`, and the page footer shows the latest recorded check.
