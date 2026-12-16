# Handoff (Claude lead, v5) — branch `claude/v5-unified`

Release branch: it ships by pull request to `main`, which deploys GitHub Pages. No credentials in this repo.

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
1. Reviews #5 through #10 (`7cda29f`, `b3e5f3d`, `4498721`, `0ee00aa`, `040bb68`, `a0c19fc`), GPT-6.3 Astra: NO SIGN-OFF. Their blockers are fixed.
2. Round cap (Paapa, relayed 2026-12-16): one final Astra review after the review #10 fixes, then ship, unless a remaining blocker is a wrong course match or a wrong affirmative. No further rounds.
3. Final review #11 (`1db3d38`): NO SIGN-OFF, two blockers, both OTHER; no wrong course match found. One (a 90-credit warning UF does not state for state college applicants) was removed after that review, so that edit is unreviewed; the other is listed below.
4. Push, merge to `main` and Pages deploy: approved by Paapa on 2026-12-15 (relayed).
5. After deploy: an Astra attempt to get a wrong affirmative from the live page (coordinator, 2026-12-15).

## Known limitations
- The audit checks course matches only. "Before you apply" restates program conditions (`apply`, `apply_sources`, read 2026-12-16); it does not check them and CI does not re-read them.
- USF Biology: FSCJ `CHM 2045` alone shows `CHM 2045C` as an uncertain lab match, while `CHM 2045C` itself meets the requirement (review #10, minor).
- USF Biology and Computer Science: the next step and cards list all prerequisites as still needed regardless of transfer level; only "Before you apply" states the level rules, and USF's two pages define the levels differently (review #11, not a course-match error).
- Eight-course input limit; Miami Dade `ACG 2001` is in the catalog with a "Historical" flag (review #11, minor).
- Some requirement-card notes use internal wording (data file paths, "an earlier version … was removed").
- Phone layout (390x844) puts the opening credit warning below the first screen; at 1366x768 it is partly visible.
- Credit-hour gaps only for catalog-verified sending credits. Grades are not read, and college-specific grade conditions are recorded only for Broward ACG 2001, 2011 and 2071 (from search excerpts of the catalog, which refuses automated reads).
- UCF is not covered. Two published records disagree for 88 course entries across the USF routes; those show "Ask advising".
