# Iteration 2 brand receipts

This records what each specialist opened and ran, and what was measured. Paths are relative to the repository root. `build/` is git-ignored and holds local evidence only.

## Crew

All four tasks share the T3 delegate-task prefix `thread:delegated-task:command%3Amcp%3A8b888ef4-72cf-406f-97f7-ffd5c3da670e%3Adelegate-task%3A`.

| Role | Task ID suffix | Provider and model |
| --- | --- | --- |
| Brand designer | `97af0166-4a9d-4b44-b2ed-153883991ae3` | Claude Sonnet 5.5 |
| Visual and UI builder | `03b335f8-79d7-4f32-85da-45d1ae75c18b` | Codex gpt-6.2-astra |
| Motion and interaction | `fdf77ce4-7bca-462e-a6dc-aaadea505672` | Claude Sonnet 5.5 |
| Critic, before | `8d2fc170-11df-4fc7-bc38-4546d308c3d2` | Antigravity, Gemini 4 Neon requested. The executed model was not reported. |
| Critic, after | `f6c04f7e-a909-4d4b-a0d9-da2d3c0ab7de` | Antigravity, Gemini 4 Neon requested. The executed model was not reported. |
| Fresh-eyes reviewer | `25806c17-f6d6-405f-a00f-03365ab15c48` | Claude Opus 5.5 |

The coordinator applied the Superpowers guidance for dispatching parallel agents, writing plans and verifying before completion.

## Skills, read at pinned commits

No skill was installed and none of their setup scripts were run.

| Skill | Pin | Opened | Decision it changed |
| --- | --- | --- | --- |
| UI UX Pro Max | `21d014575319fbfe42a16a2f087c28683fdbca25` | `ui-ux-pro-max/SKILL.md`, `brand/SKILL.md`, and the colors, google-fonts and products CSV files, read as data | The e-learning palette row of teal plus a darkened orange accent became Palm plus Citrus, with a separate Citrus ink token for orange text |
| Superpowers | `0722921d5542fc593105c27bd52630babd8b8c2a` (local plugin) | brainstorming; parallel dispatch, plans and verification | The token contract went to the coordinator before any brand files were written |
| Impeccable | `860a7c226d3a5e4e18779a6565a2be24bba69bc0` | SKILL, critique, rubric, craft-floor | Structure for the before and after critiques |
| Taste | `952435f63acece7d2fcb4b4d3c1786c1c43603e0` | SKILL, gate, system, layout-v4, copy | Pushback on generic layout and copy |
| Emil Kowalski | `fba220cc17cf5699e925e6b7eac006c36eed0d00` | animate, emil-design-eng, animation-performance | A 200 ms CSS entering transition and pointer-only hover, with zero motion under reduced motion |

## Brand references

The three references were opened in the T3 browser at 1440×900 on 2026-12-09. Only patterns were borrowed. No assets were copied.

| Reference | Pattern borrowed | Where it went |
| --- | --- | --- |
| crema-template.modulify.website | A giant headline with one accent-colored word | "Know your next step *before* you transfer." |
| kubik-template.modulify.website | Numbered stages, "01/05" | The 01–05 stops along the Pathway motif |
| flow-craft-template.modulify.website | The primary input lives inside the hero | The illustration never displaces the form. On phones it follows the form. |

The palette, type and asset provenance are in [guidelines.md](guidelines.md).

## Checks and measurements

These are the builder's final runs on this machine, taken from their logs.

| Check | Result | Evidence |
| --- | --- | --- |
| Playwright, desktop 1440 and phone 390 | 24/24 passed in 1.8 min, including the original 20 scenarios | `build/product/iteration-2/verified.log` |
| Chrome audit, 390/768/1440 | 24 views, zero axe violations, zero horizontal overflow | `build/product/iteration-2/final-audit/audit.json` |
| Python suite | 291 tests OK | `build/product/iteration-2/unit.log` |
| Package comparison | 20 assets and LICENSE match | `build/product/iteration-2/package.log` |
| Product budget | **Fails.** 6,039 physical lines in 37 files against the strict 5,635 comparator, measured. The scanner counts 99 lines from the WOFF2 font and 93 license lines. The gate was not changed. | `build/product/iteration-2/budget.json` |
| Page weight | 56,816 bytes at baseline and 76,774 bytes for the candidate, +19,958 bytes (+35.1%) | `build/product/iteration-2/before.json`, `after.json` |
| Median LCP, 1440×900 | 112 ms before, 212 ms after (+100 ms) | same files, local `file://` |
| Median LCP, 390×844 | 96 ms before, 188 ms after (+92 ms) | same files, local `file://` |

The LCP figures are local disk loads with five fresh contexts per size. Hosted and field LCP remain unmeasured.

The motion probe ran with full and reduced motion at both widths. It found no geometry changes and zero running animations under reduced motion, as reported by the coordinator; the probe's log path was not handed to this receipt. An earlier pinned baseline test flaked once and then passed when run on its own. The final 24/24 suite run above is the result of record.

The fresh-eyes reviewer completed the task at both viewports. They flagged an initial phone fold problem and a result that didn't show which course and school it was about. The builder then compacted the phone layout so the submit button ends at y=762, added the selected course and origin to the result, added outcome tints, and ran a regression check. The existing Fall evidence sort remains, with explicit dates.

When the brand guide is opened from disk, the font preload logs a console warning. The font itself loads, confirmed by both the brand designer's render and the builder's measurement. PR #29 iteration 1 CI was green, with the publish step skipped.

## Artifacts

- Screenshots, iteration 1 against iteration 2:
  - before: `build/product/iteration-2/before-1440.png`, `before-390.png`
  - after: `build/product/iteration-2/after-1440.png`, `after-390.png`
- Goldens:
  - `showcase/copilot/goldens/{1440,390}/iteration-2-{default,complete,missing,brand}.png`
- Traces:
  - `build/product/iteration-2/verified-traces/student-iteration-2-student-journey-1440/trace.zip`
  - `build/product/iteration-2/verified-traces/student-iteration-2-student-journey-390/trace.zip`
- Brand page:
  - `showcase/copilot/brand/index.html`
  - `docs/brand/guidelines.md`
