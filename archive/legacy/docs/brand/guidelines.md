# Florida Transfer Pathway brand

A warm, plain-spoken guide for Florida students. One idea runs through the whole brand: a winding road that turns into an arrow. The specimen page is [`showcase/copilot/brand/index.html`](../../showcase/copilot/brand/index.html). Tokens live in [`tokens.css`](../../showcase/copilot/brand/tokens.css). Link that file before any app stylesheet and use only its `--fp-*` names.

## Logo

[`logo.svg`](../../showcase/copilot/brand/logo.svg) is an original mark: a citrus road with a dashed sand centre line, bending twice inside a palm rounded tile and ending in an arrowhead. The lockup is the mark plus "Florida Transfer **Pathway**" set in HTML text, with "Pathway" at weight 800 in Palm (Citrus on Ink). Keep clear space of half the mark's width on every side. The minimum size is 24px. Don't recolor, rotate or outline the mark.

## Color

| Token | Hex | Role | Contrast |
| --- | --- | --- | --- |
| `--fp-palm` | `#0F5C46` | Primary, buttons | White 7.96:1 |
| `--fp-citrus` | `#F28C1B` | Loud accent: road, fills, marks | Ink on it 5.75:1. **Never text on light (2.1:1).** |
| `--fp-citrus-ink` | `#9E4A06` | Orange read as text | 5.31:1 on sand, 4.93:1 on peach |
| `--fp-gulf` | `#0A5F86` | Links, info, focus ring | 6.10:1 on sand |
| `--fp-sand` | `#F7EEDF` | Page background | — |
| `--fp-ink` | `#14302A` | Text | 12.28:1 on sand |
| `--fp-shell` / `--fp-muted` / `--fp-line` | `#FFFCF6` / `#4A5D55` / `#D9CBB3` | Cards / secondary text (6.86:1 on shell) / borders | — |
| `--fp-leaf` / `--fp-peach` / `--fp-sky` | `#DCEBDD` / `#FBE3C8` / `#D8ECF2` | Outcome card tints | Palm on leaf 6.43:1, Gulf on sky 5.74:1 |

The contrast ratios were computed with the WCAG 2 relative-luminance formula.

## Type

Use one family, Figtree, a variable font with weights 300 to 900. Display text uses `--fp-display-weight` (800) with −0.035em tracking. Headings use 700, and body text uses 400 at a line height of 1.55. Labels use 700 in uppercase with +0.08em tracking. The fluid scale runs from `--fp-step--1` to `--fp-step-5`. Size contrast does the work a second face would.

The font file is `figtree-latin.woff2`, 11,248 bytes, covering Basic Latin plus curly quotes, dashes, ellipsis, ×, · and arrows. It was built from `ofl/figtree/Figtree[wght].ttf` at google/fonts commit `1179807583d55291a13604e30b6affd988d08bb4` with fontTools 4.55.3 `subset`, already installed. The source TTF has SHA-256 `26ad3db9…6fb714`. The license is SIL OFL 1.1, and [`OFL.txt`](../../showcase/copilot/brand/OFL.txt) ships beside the font. No Reserved Font Name is declared. The fallback is `system-ui`.

## Motif and states

The motif is called the Pathway. It is a single Citrus stroke with round caps, a dashed Sand centre line and an arrowhead at the end. Steps sit on it in this order: 01 Your school → 02 Destination → 03 Major → 04 Term → 05 Next step. Numbers carry the order, so it still reads without the line. [`landscape.svg`](../../showcase/copilot/brand/landscape.svg) is an original, decorative illustration of a gulf, sun, palms and the road, marked `aria-hidden`. On screens 700px wide or narrower it is a band no taller than 120px and must never push the form below the fold.

Every outcome state pairs an icon with a text label: a check for `--fp-ok-*`, a triangle for `--fp-warn-*` and a question mark for `--fp-unknown-*`. Color only reinforces the label. Focus uses `--fp-focus`, a 2px Shell gap with a 3px Gulf ring.

Depth comes from `--fp-shadow-1` and `--fp-shadow-2` (warm, layered), `--fp-radius-s/m/l` (8/16/28px) and a 7% dot grain inside the landscape only.

## Do and don't

- Do keep the student's form first, and lead results with the next action.
- Do place a dated source chip beside the claim it supports.
- Do keep a friendly "not official advising" note near every result.
- Don't set Citrus text on light backgrounds or signal status with color alone.
- Don't use university logos, stock photos of people or a second display face.
- Don't animate the road unless `prefers-reduced-motion` is off.

## Pattern provenance

The three references were opened on 2026-12-09 in a T3 browser at 1440×900. Only patterns were borrowed. No assets were copied.

- **Crema** template: a giant display headline with one accent word in a different color. This became "Know your next step *before* you transfer." with the accent word in Citrus ink.
- **Kubik** template: numbered stages ("01/05 Survey → 02 Foundation…"). This became the numbered 01–05 stops on the Pathway.
- **FlowCraft** template: the primary input lives inside the hero. This is the rule that the illustration sits behind or above the form and never displaces it.
- **UI UX Pro Max** at `nextlevelbuilder/ui-ux-pro-max-skill@21d014575319fbfe42a16a2f087c28683fdbca25`: `SKILL.md`, `brand/SKILL.md`, and `colors.csv` / `google-fonts.csv` / `products.csv` were read as data. No scripts were run. The "Online Course/E-learning" row (teal plus achievement orange, accent darkened for contrast, dark text on the accent) set the palm-plus-citrus structure and the separate Citrus ink token. Its rules on 44px targets, no color-only status and SVG icons instead of emoji were applied.
- **Superpowers** at `0722921d5542fc593105c27bd52630babd8b8c2a` (local plugin): brainstorming. The design intent was sent to the coordinator before the files were built.
