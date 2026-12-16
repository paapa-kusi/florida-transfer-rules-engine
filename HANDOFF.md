# Handoff (Claude lead, v5) — branch `claude/v5-unified`

Not merged to `main`, not deployed, not published. No credentials in this repo.

## What exists
- **Product**: `audit/` (static page, opens file:// or any static host; served at the site root by `.github/ci/package_pages.sh`). Menu-driven audit only: FSCJ → UF Warrington on load, 5 colleges × UF/USF, 1–8 courses, presets. No free-text box and no model call.
- **Data**: `data/equivalency/**` (USF lookup ingests, UF Warrington matrix, statewide-numbering rule rows), `data/requirements/*.json` (`"exact": true` marks codes a page names in full), `data/courses/*`. Build: `python3 scripts/derive_uf_rule_rows.py && python3 scripts/build_audit_data.py`; check: `python3 scripts/validate_data.py`.
- **How doubt is handled** (`audit/engine.js`, `doubts`): a match that assumes a "C" course, an option marked `"doubt"` in the requirement data, rests on records that disagree, or contradicts a two-course prerequisite shows "Ask advising" and is not counted as met. A course is suggested for registration only when the current catalog lists it and taking it would complete the requirement without doubt. Zero credit hours in the lookup mean "not recorded" and are never compared.
- **Tests**: `node --test audit/engine.test.cjs` (includes checks across every route: adding courses never downgrades a requirement; nothing is met on an assumed or disputed match; following the suggested courses completes the requirement) and `node audit/browser.test.cjs` (Playwright via `.github/ci/browser`, system Chrome).

## Evidence (see `eval/RESULTS.md`)
The question sets measured the free-text box, which has been removed. They are history: no set passed its gate, and no accuracy figure is claimed for the menus. The menus are checked by the tests above and by independent review.

## Decisions (Paapa, relayed 2026-12-13)
- Gate: accept the measured first-run numbers; no 8th set; do not claim the zero-wrong-affirmative gate.
- UCF left out of the unified front door: the old snapshot has only Valencia->UCF named matches (no program requirements, credit hours, effective dates or denials), and no eval set treats UCF as supported.
- Dropped from the old page: the UF Physics II "Student check" widget (offered "Another Florida school") and the research evidence library. They remain on `product/no-click-auditor`.
- Frozen 57-question study: done by the previous crew; summary and scores in `eval/frozen57/`, comparison in `eval/RESULTS.md` (different task, not a head-to-head).

## Open items
1. Reviews #5 through #9 (`7cda29f`, `b3e5f3d`, `4498721`, `0ee00aa`, `040bb68`), GPT-6.3 Astra: NO SIGN-OFF. Their findings are addressed; a fresh blind review must sign off before any push.
2. Push, merge to `main` and Pages deploy: approved by Paapa on 2026-12-15 (relayed), only after a zero-blocker review.

## Known limits
The "Before you apply" text restates the conditions recorded in `data/requirements/*.json` (`apply`), observed 2026-12-11; the audit does not check them. Credit-hour gaps only for catalog-verified sending credits. Grades are not read, and college-specific grade conditions are recorded only for Broward ACG 2001, 2011 and 2071 (from search excerpts of the catalog, which refuses automated reads). UCF is not covered. Two published records disagree for 88 course entries across the USF routes; those show "Ask advising". The phone layout puts the opening credit warning just below the first screen.
