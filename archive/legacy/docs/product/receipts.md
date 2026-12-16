# Student flow receipts

Design mapping at base `1f95f7ba2578922fbb7e86c307cff85a76e5dea4` on `redesign/student-next-step`. The [student flow](user-job.md) defines the acceptance criteria. Public documents were consulted as references. No third-party code, assets, or datasets were imported.

## Design references

| Reference and revision | Applied decision |
| --- | --- |
| Installed Superpowers, clean checked files at `0722921d5542fc593105c27bd52630babd8b8c2a`. Read `skills/brainstorming/SKILL.md`, `skills/writing-plans/SKILL.md`, and `skills/verification-before-completion/SKILL.md`. | Use the supplied brief as a bounded product slice and hand off acceptance conditions with observable checks. Record what was verified before claiming a result. |
| UI UX Pro Max at `ad81b313fe9708039bde40a286605540bab736e9`. [SKILL.md](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill/blob/ad81b313fe9708039bde40a286605540bab736e9/.claude/skills/ui-ux-pro-max/SKILL.md) · [Quick reference](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill/blob/ad81b313fe9708039bde40a286605540bab736e9/.claude/skills/ui-ux-pro-max/references/quick-reference.md) | Use visible labels, keyboard focus and mobile-friendly targets. Reveal lecture and lab only after the scope gate. Keep failed validation close to the affected inputs. |
| Impeccable at `966f84e52e6f3b1f4d01abe412677b03d15cbaa9`. [SKILL.md](https://github.com/pbakaus/impeccable/blob/966f84e52e6f3b1f4d01abe412677b03d15cbaa9/.agents/skills/impeccable/SKILL.md) · [Shape](https://github.com/pbakaus/impeccable/blob/966f84e52e6f3b1f4d01abe412677b03d15cbaa9/.agents/skills/impeccable/reference/shape.md) · [Operate](https://github.com/pbakaus/impeccable/blob/966f84e52e6f3b1f4d01abe412677b03d15cbaa9/.agents/skills/impeccable/reference/operate.md) | Treat the page as a task tool. Make the form and next action primary, use familiar controls, and give empty and failure states a concrete recovery. |

The mapper used the repo's `.omp` plan-test-build, public-source-research, source-evidence-gate, portfolio-evidence, and independent-review guidance for source provenance, acceptance cases and the distinction between checks and review. External skill materials were read only. No installer, search script, launcher, hook or skill code ran. Taste was skipped because the two requested design references covered the flow and visual hierarchy. Emil was skipped because the redesign requires no motion-heavy interaction.

## Public advising patterns

Observed December 7, 2026. The sources are public links used for paraphrased interaction observations. No reuse license or source artifact ingestion is asserted.

- **FloridaShines** · In **Access the Common Prerequisites Manual**, the student filters by institution and program. The page separately explains prior manuals and catalog-year applicability. Adopt explicit institution and major inputs and visible scope beside the result. UF's application-term constraint comes from UF's own Computer Science section. [FloridaShines Common Prerequisites Manual](https://www.floridashines.org/common-prerequisites)
- **Transferology** · Its results guidance makes a distinct state for courses the destination has yet to evaluate and directs students to confirm with the school. Adopt an explicit **Transfer credit** uncertainty and the official advising action. The frozen pilot has no match-percentage denominator or award authority. [Transferology Support Center, What Do My Search Results Mean?](https://transferology-support.collegesource.com/article/632-what-do-my-search-results-mean-will-my-courses-transfer)

## Frozen product evidence

- The mapper read `showcase/copilot/data.js`, `docs/copilot/uf-student-check.md`, and the two corresponding clause records in `policy/florida-typed-clauses.json`. A read-only Node VM inspection found nine rows and 68 library passages. The rows contain one MET, five NOT_MET, and three `INSUFFICIENT_EVIDENCE` outcomes. Each determinate row contains the two controlling identifiers. The three abstentions have empty citation arrays.
- The two registered clauses share the UF advising URL and registry digest `6b31d60d1af12054633b1295cd0e3210b3805c186646539d4f2a7e47e2f48c4f`. The frozen observation date is December 6, 2026. A public page check on December 7 found the Computer Science course list and the Spring 2027 **application term** wording. That check does not refresh the frozen digest or establish publication date. [UF Academic Advising Center, Computer Science section](https://www.advising.ufl.edu/clas-transfer-center/prospective-students/)
- The subject is one Physics II prerequisite, with a corresponding lab and completion before transfer. The source and table supply no personalized origin equivalency, awarded credit, or admissions decision. [Prior release and reproduction](../copilot/uf-student-check.md)

## Baseline artifacts and contributor receipts

The coordinator separately captured the live Pages baseline at 1440 × 900 and 390 × 844 CSS pixels before edits. On `#student-check`, completing lecture and lab returned met, and completing lecture with a missing lab returned not met. The public capture showed the report-first landing and no full transfer-plan entry or origin picker. The paired screenshots below are from the reproducible local baseline and candidate. [Public baseline page](https://paapa-kusi.github.io/florida-transfer-rules-engine/showcase/copilot/)

| CSS viewport | Default | Lecture and lab complete | Lecture complete and lab missing |
| --- | --- | --- | --- |
| 1440 × 900 | [Before](../../showcase/copilot/goldens/1440/before-default.png) · [After](../../showcase/copilot/goldens/1440/after-default.png) | [Before](../../showcase/copilot/goldens/1440/before-complete.png) · [After](../../showcase/copilot/goldens/1440/after-complete.png) | [Before](../../showcase/copilot/goldens/1440/before-missing.png) · [After](../../showcase/copilot/goldens/1440/after-missing.png) |
| 390 × 844 | [Before](../../showcase/copilot/goldens/390/before-default.png) · [After](../../showcase/copilot/goldens/390/after-default.png) | [Before](../../showcase/copilot/goldens/390/before-complete.png) · [After](../../showcase/copilot/goldens/390/after-complete.png) | [Before](../../showcase/copilot/goldens/390/before-missing.png) · [After](../../showcase/copilot/goldens/390/after-missing.png) |

| Role | Runtime and identity | Work evidenced here |
| --- | --- | --- |
| Coordinator | Codex `gpt-6.2-sol`, medium | Public baseline and local pre-edit commands. Read Superpowers `writing-plans`, `test-driven-development`, `requesting-code-review` and `verification-before-completion` first sections at the installed pin above, plus `.omp` plan-test-build, independent-review, and source-evidence-gate. Assigned disjoint ownership, baseline/test-first, and separate review. |
| Mapper | Codex `gpt-6.2-sol`, medium. Local T3 receipt `thread:delegated-task:command%3Amcp%3A9fe66ea5-9704-467f-93da-7b57cd87d161%3Adelegate-task%3A10053907-faf8-4b55-8152-21227c30f585` | Frozen data mapping, source checks, interaction contract and documentation validation. |
| Builder | Codex `gpt-6.2-astra`, medium. Local T3 receipt `thread:delegated-task:command%3Amcp%3A9fe66ea5-9704-467f-93da-7b57cd87d161%3Adelegate-task%3A65f55fe7-f8a5-47ca-b8db-bb05a6c10b9f` | Implemented and exercised the local candidate, including test-first regressions and packaging. |

The coordinator reported these pre-edit commands passed. The reported baseline product budget was 5,624 lines against a 5,635 line limit.

```sh
node showcase/test.mjs
node showcase/explorer/test.mjs
python3 -B benchmarks/copilot/export_pilot.py --check
python3 -B scripts/check_product_budget.py --offline
```

The mapper reran `python3 -B benchmarks/copilot/export_pilot.py --check` successfully. A read-only Node assertion checked all nine distinct status pairs, the expected decisions and abstentions, and both exact controlling IDs, source URL and observation date. `git diff --check` passed, and a local link and whitespace scan covered all three design documents. The mapper also checked the frozen input paths against the base and confirmed the original handoff bytes were preserved. These are design and frozen-data checks. The builder owns candidate browser verification.

## Independent review and fixes

Both reviewers used Claude Sonnet 5.5 with medium reasoning through Claude Code.

- The fresh walkthrough opened the task and default student URL initially. In system Chrome on `file:`, it exercised both viewports, completed, missing and unsure labs, UCF rejection, and the evidence path. The reviewer hesitated when “physics” missed the current rule, “Not sure” conflated completion with acceptance, rule text was distant from its citation, and mobile link targets were small. The builder added search coverage, clarified uncertainty, put the rule text beside dated citations, and enlarged mobile targets. The builder also clarified credit uncertainty and added an explicit reduced-motion assertion. [Fresh student transfer walkthrough](t3-thread://v2/f063e254-81ca-447d-a5bc-967c0f5354b8/thread:delegated-task:command%3Amcp%3A9fe66ea5-9704-467f-93da-7b57cd87d161%3Adelegate-task%3A2ee27f61-036b-42db-b4b8-bcb74760b0ee)
- The verifier read the top of README, START, AGENTS, the project independent-review skill, and the product brief and receipts. It ran the 20 Playwright tests on a scratch copy, repeated the three-width audit, and used separate system Chrome probes for all nine pairs, both courses and both student viewports. It compared the packaged student files to the worktree and found no blocking defects. It flagged thin unsupported-destination guidance, portable receipt links, and unverified screen-reader announcements. It measured 53,678 raw bytes at baseline and 56,680 for the independently reviewed HTML, JavaScript, CSS and data bundle. The reviewed product budget was 5,628 lines against the strict limit of 5,635. Latency and performance improvement were unmeasured. [Independently verify revised student check](t3-thread://v2/f063e254-81ca-447d-a5bc-967c0f5354b8/thread:delegated-task:command%3Amcp%3A9fe66ea5-9704-467f-93da-7b57cd87d161%3Adelegate-task%3Ab6fc15ce-bde9-4bec-8eb8-e483642ef11e)

## Local reproduction and evidence

Run the browser commands from the worktree root with the existing browser tools and local Chrome. The test uses local files.

```sh
.github/ci/browser/node_modules/.bin/playwright test -c showcase/copilot/playwright.config.cjs
node showcase/copilot/browser-audit.mjs .github/ci/browser/node_modules/playwright .github/ci/browser/node_modules/axe-core '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome' build/product/audit
node showcase/test.mjs
node showcase/explorer/test.mjs
python3 -B benchmarks/copilot/export_pilot.py --check
python3 -B showcase/export.py --check
python3 -B -m unittest discover -s tests
python3 -B scripts/check_product_budget.py --offline
shasum -a 256 -c build/product/pre-review-protected.sha256
git diff --check
```

- The reviewed candidate passed 20/20 Playwright tests. The independent browser audit covered every frozen pair at 390, 768 and 1440 CSS px, with 18 audited views and zero axe violations or horizontal overflow. [Audit JSON](../../build/product/audit/audit.json)
- The builder ran both Node smoke suites and both export checks successfully. The Python suite passed 291 tests. The protected checksum manifest covers the six before screenshots and the frozen data bundle. [Python log](../../build/product/python.log) · [Protected checksum manifest](../../build/product/pre-review-protected.sha256)
- The builder staged the Pages inputs locally and ran `bash build/product/package-check/.github/ci/package_pages.sh`. All 12 asset bytes matched the worktree at that stage. The verifier independently compared the four packaged student files. [Independently reviewed package](../../build/product/package-check/build/pages.i942xi/showcase/copilot/index.html)

## Final unsupported-destination copy check

For UCF and other unsupported destinations, the result now directs students to the destination's official admissions site, tells them to look for Transfer Admissions or search for “transfer advising”, and suggests bringing the course code, major and entry term. The targeted UCF assertion failed before the copy edit. The builder reran the full Playwright command above and all 20 tests passed at the two configured viewports in 26.6 seconds without updating screenshots. The earlier independent review applies to the candidate immediately before this scoped copy change. [Expected failure](../../build/product/advising-red.log) · [Final Playwright log](../../build/product/verification.log) · [Phone student journey trace](../../build/product/test-results/student-after-student-journey-390/trace.zip) · [Phone unsupported-destination trace](../../build/product/test-results/student-keyboard-path-and-unsupported-destination-390/trace.zip)

The final budget was 5,630 product lines against the strict 5,635 limit. `python3 -B build/product/check-package.py` rebuilt the local package and compared all 12 assets and LICENSE byte-for-byte. `git diff --check` and all seven protected checksums passed. [Final budget](../../build/product/budget.json) · [Final packaged student page](../../build/product/package-check/build/pages.4npiPW/showcase/copilot/index.html)

Real screen-reader announcements remain unverified. The next validation is to use VoiceOver or NVDA to check how the result and unavailable message are spoken after submission.
