# Transfer case explorer UX audit

Open [the explorer](../../showcase/explorer/index.html) from a local checkout. It loads the frozen [CLI export](../../showcase/data.js). The legacy entry point and its six pinned showcase files were preserved at reviewed base `4a04df672bc39ab1c7669d857813ff4641166c8e`. The explorer opens on the hypothetical Santa Fe-to-UF Economics case, with the CLAS Computer Science term comparison and four other collections selectable in the same form.

[Hero PNG · Engineering CS with unknown Physics I lab evidence](hero.png) · [After audit results](after/findings.json) · [Baseline defaults](before/findings.json) · [Baseline exceptional states](before/exceptional-states.json)

## Findings

All sizes and positions below are measured in CSS pixels. Viewports were 390 × 844, 768 × 1024, and 1440 × 900 with device scale factor 2. The hero is a 1440 × 900 screenshot at CSS scale.

| Check | Before | After |
| --- | --- | --- |
| Default state | Opened on the CLAS term pair. The first decision text was below the input and scope details. | Opens on the Florida snapshot. The current decision heading starts at y=523, 407, and 468 at the three widths, respectively. |
| Horizontal overflow | 0 at all three widths in the supplied default and exceptional runs. | 0 across 102 runs, including a 425-character unbroken source-label token. |
| Selector labels | The initial explorer at `6bc954b` clipped long labels, including the IRSC limited-access qualifier. | Every option in the visible selectors fits the measured text budget at the three widths in both themes. The CLAS options retain Fall 2026 and Spring 2027 with lab evidence present. The IRSC option retains Fall 2025 and the unknown start date. At 390 px, those three labels measure 260.1, 280.1, and 280.8 px against a 289 px budget in both themes. The full chosen wording provides the accessible description and wraps below the selector. |
| Touch targets | The selected control measured 44 px high. | Every measurable link, select and disclosure was at least 44 × 44 px across all tested states. |
| Keyboard | The skip link received initial focus. | The skip link focuses main. Tab reaches both selectors and the evidence disclosure. The mode selector shows a 3 px focus outline and Enter opens the disclosure. Collection changes were asserted through Playwright's native select API. |
| Accessibility and contrast | Historical default reported a nested complementary landmark. Forced loading and error also reported three prohibited ARIA attributes. | Zero axe violations and zero incomplete color-contrast results across 102 checks. The live status contains the missing Physics I lab detail or the explicit lack of a matching receiving policy when those inputs apply. The paired status starts each result with its visible term heading and outcome. |
| Policy dates and sources | Date and source details appeared within the verdict or evidence body. | Per-case timeline identifies the evaluated term, date or source observation with its own label. Evidence retains public links, IDs, scope, and the original fixture results. |
| Local and project-path assets | Baseline reproduced on local files. | Local files passed. An intercepted HTTPS project subpath loaded and ran the same files without a server. Hosted GitHub Pages remains unverified. |
| Dark appearance | The baseline declared a light scheme. | All 51 dark checks passed with the system dark scheme emulated. |

## Cases and capture index

The 102 checks are the following 17 states × three widths × two color schemes. Each state ran through real Chrome and axe. There are also 36 selector checks, one per collection and viewport/theme configuration. The capture set includes the eleven matching light states plus the Florida default in dark at each width. Six additional states are recorded in the results JSON. Each linked capture preserves every pixel of the corresponding full-page PNG in lossless WebP.

| State and expected result | 390 before / after | 768 before / after | 1440 before / after |
| --- | --- | --- | --- |
| Santa Fe → UF Economics, listed courses present. A.A. route applies, selected check met, admission undetermined | [Before](before/390-florida.webp) / [After](after/390-florida.webp) | [Before](before/768-florida.webp) / [After](after/768-florida.webp) | [Before](before/1440-florida.webp) / [After](after/1440-florida.webp) |
| UF CLAS CS with missing Physics II and lab. Fall 2026 transition review, Spring 2027 selected check unmet | [Before](before/390-pair.webp) / [After](after/390-pair.webp) | [Before](before/768-pair.webp) / [After](after/768-pair.webp) | [Before](before/1440-pair.webp) / [After](after/1440-pair.webp) |
| Fall 2026 UF CLAS CS. Transition review under the matched term | [Before](before/390-versions.webp) / [After](after/390-versions.webp) | [Before](before/768-versions.webp) / [After](after/768-versions.webp) | [Before](before/1440-versions.webp) / [After](after/1440-versions.webp) |
| IRSC limited-access question. Institution route evidence cannot resolve program admission | [Before](before/390-retrieval.webp) / [After](after/390-retrieval.webp) | [Before](before/768-retrieval.webp) / [After](after/768-retrieval.webp) | [Before](before/1440-retrieval.webp) / [After](after/1440-retrieval.webp) |
| Fictional Letters & Science on September 1, 2025. Enrollment continuity unknown | [Before](before/390-audit.webp) / [After](after/390-audit.webp) | [Before](before/768-audit.webp) / [After](after/768-audit.webp) | [Before](before/1440-audit.webp) / [After](after/1440-audit.webp) |
| Fictional Spring 2024 course with matching Area 4 approval. Contributes | [Before](before/390-historical.webp) / [After](after/390-historical.webp) | [Before](before/768-historical.webp) / [After](after/768-historical.webp) | [Before](before/1440-historical.webp) / [After](after/1440-historical.webp) |
| Fictional other college. Receiving breadth policy missing | [Before](before/390-abstain.webp) / [After](after/390-abstain.webp) | [Before](before/768-abstain.webp) / [After](after/768-abstain.webp) | [Before](before/1440-abstain.webp) / [After](after/1440-abstain.webp) |
| Cleared college selection via test instrumentation. No case or source is available | [Before](before/390-empty.webp) / [After](after/390-empty.webp) | [Before](before/768-empty.webp) / [After](after/768-empty.webp) | [Before](before/1440-empty.webp) / [After](after/1440-empty.webp) |
| Original long source text in the IRSC limited-access question. Source link remains readable | [Before](before/390-long.webp) / [After](after/390-long.webp) | [Before](before/768-long.webp) / [After](after/768-long.webp) | [Before](before/1440-long.webp) / [After](after/1440-long.webp) |
| Temporary HTML and CSS fixture without scripts. Loading placeholder and hidden input controls | [Before](before/390-forced-loading.webp) / [After](after/390-forced-loading.webp) | [Before](before/768-forced-loading.webp) / [After](after/768-forced-loading.webp) | [Before](before/1440-forced-loading.webp) / [After](after/1440-forced-loading.webp) |
| Temporary fixture with explorer script present and data file absent. Recovery text and hidden input controls | [Before](before/390-forced-error.webp) / [After](after/390-forced-error.webp) | [Before](before/768-forced-error.webp) / [After](after/768-forced-error.webp) | [Before](before/1440-forced-error.webp) / [After](after/1440-forced-error.webp) |
| IRSC source label with an injected unbroken token. No horizontal overflow | JSON only | JSON only | JSON only |
| Historical approval missing. Insufficient evidence | JSON only | JSON only | JSON only |
| Historical approval in Area 3. Does not establish Area 4 | JSON only | JSON only | JSON only |
| IRSC Fall 2025 rollout. Unknown policy version | JSON only | JSON only | JSON only |
| Engineering CS with unknown Physics I lab evidence. A.A. applies and the selected UF check has insufficient evidence | JSON only | JSON only | [Hero](hero.png) |
| Florida requested date outside the snapshot. Outside verified snapshot | JSON only | JSON only | JSON only |

Dark Florida captures are available for [390 px](after/390-florida-dark.webp), [768 px](after/768-florida-dark.webp), and [1440 px](after/1440-florida-dark.webp). The before PNGs are in the supplied `.superpowers/sdd/PLAN/ux-baseline` directory. The browser command below produces the after PNGs.

## Reproduce locally

Use Node with the already unpacked local packages. The standard Chrome launch uses the DevTools pipe. Requests from the pages are blocked or fulfilled with local files.

```sh
python3 -B -m unittest discover -s tests
python3 -B showcase/export.py --check
node showcase/test.mjs
node showcase/explorer/test.mjs
node showcase/explorer/browser-audit.mjs \
  /tmp/transfer-browser-preflight.DmOujB/pw \
  /tmp/transfer-browser-preflight.DmOujB/axe \
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome' \
  /tmp/transfer-ui-audit
```

Measured with Node 23.6.1, Chrome 158.0.8127.108, Playwright Core 1.58.2, and axe-core 4.11.1. The Python suite passed 231 tests. Export checking confirmed the frozen browser data matched the CLI. Both Node smoke checks passed.

The [V8 receipt](after/explorer-v8-coverage.json) records Chrome's detailed precise coverage under all six viewport and theme configurations. Both entry points ran their six collections and executed their own recovery script in a fixture with `data.js` absent. The explorer samples also include the exceptional states and the intercepted project subpath. The loading fixture is HTML and CSS only.

| Script | Executed source ranges | Total recorded source ranges |
| --- | ---: | ---: |
| `showcase/explorer/explorer.js` | 118 | 135 |
| `showcase/app.js` | 72 | 89 |

Across the 34 document samples, the source-range counts deduplicate by script path and V8 start/end offsets across sampled documents. A range counts as executed if any sample reports a nonzero count. The denominator is the union of ranges V8 emitted under these runs. Nested ranges may overlap and V8 may report a coarse function range for unexecuted code. The counts measure emitted source ranges. They provide neither line nor branch coverage. Generated data, axe and harness scripts are excluded. The local Python test command above verified behavior. Python entry-point coverage is measured separately by CI.

Lighthouse remains pending. Offline inspection of the cached Lighthouse 13.0.1 dependency chain found that `@paulirish/trace_engine@0.0.61` requests `third-party-web@latest`. The cached package metadata resolves that tag to `0.30.0`, while only the `0.27.0` tarball is cached. The normal Lighthouse CLI adapter also connects via an HTTP debugging endpoint. A pipe-only programmatic run would require the full local dependency chain. No Lighthouse score was measured.

Axe is an automated audit. Screen-reader speech and native select-popup keyboard selection were outside the automated run. Selector fit uses the computed font and control width with room reserved for the native arrow. Policies use the exported snapshot or terms shown in the explorer. Coursework is hypothetical, source observation dates can differ from effective dates, and actual admission remains undetermined. The retrieval comparisons and synthetic stage fixtures are inherited from the showcase.

## Walkthrough and handoff

Start with Economics, then choose Engineering Computer Science with the unknown Physics I lab. The statewide route still applies and the program screen shows insufficient evidence. Open the hypothetical evidence to see the missing input, then use the policy timeline and UF CISE source to verify which check was applied. Switch to the CLAS term pair and read the term-limited results and dated retrospective observation. For an explicit abstention, choose the fictional college without a matched policy.

Portfolio wording supported by this audit: Built a static transfer-policy explorer with case timelines and linked evidence, and verified six case collections and exceptional states using Chrome at three viewport sizes.

The next documentation slice can link the new entry point and use the tested hero PNG. A fresh UI review can re-run the browser command and manually verify screen-reader output and the native keyboard menu.
