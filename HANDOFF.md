# Transfer Copilot handoff

The UF prerequisite workflow shipped in PR #25. The [public Pages site](https://paapa-kusi.github.io/florida-transfer-rules-engine/showcase/copilot/) is an evidence browser. It filters published passages and shows a fixed transfer example. The student page includes an offline [Physics II prerequisite check](docs/copilot/uf-student-check.md) generated from the typed verifier. The legacy CLI and static explorer replay scoped decisions and historical examples.

## Architecture and current workflow

- `typed_policy.py` and the policy registry govern scope, term, cutoff, and controlling evidence. `copilot/verification.py` translates those decisions and citations for Copilot.
- `copilot.ask` takes a typed JSON fact with a pinned local Ollama model. It runs the verifier first. The model can suppress a verified answer by failing to select controlling evidence.
- `copilot/retrieval.py` and `copilot/course_eval.py` contain retrieval and evaluation utilities. The public evidence browser uses exported benchmark passages. These utilities do not establish actual credit awards.

The CLI runs from a fresh clone with `python3 -B app.py florida-clas-pair`. It uses a hypothetical input. Open `showcase/copilot/index.html` to run the scoped prerequisite check from a fresh clone. The local model flow has additional setup. See the [release baseline](docs/copilot/release-baseline.md) for measurements and proof.

## Open queue

1. Extend the bounded student workflow to additional verified questions. Maintain separate credit, prerequisite, and admission scopes.
2. Extend the [SCNS identity pilot](docs/copilot/scns-identity-pilot.md) and separately admit more dated university decisions. LoRA and reranking tied zero-shot on nine held-out two-candidate rankings. General credit equivalency remains unverified. [Source audit](docs/copilot/equivalency-data-gaps.md)
3. Expand the verified policy scope against a separate freeze. The [37-question gate trial](docs/copilot/verifier-ablation.md) measured zero unsafe emissions and zero released answers for both models. The [Qwen/Llama development grades](docs/copilot/qa-7b-8b-development.md) and [completed Gemini statute diagnostic](docs/copilot/alienware-inference.md#statute-only-development-diagnostic) have different cohorts.
4. The active LOC gate passes after retiring the spent release harness. Keep native validation live and preserve the pinned [retired release regressions](docs/copilot/retired-release.md). Verify privacy, keyboard and mobile accessibility, failure handling, and end-to-end latency as coverage expands. Track [the competition](docs/competitive.md) and release only measured improvements.

The earlier 96-case release stopped at coursework schema validation before sealing predictions or opening gold. Its attempt remains consumed. The preserved handoff contains paths relative to its former location at the repository root. [Archived outcome](archive/overnight/outcome.md) · [Previous handoff](archive/overnight/pre-copilot-handoff.md)

## Student-first redesign handoff

The local student page leads with a next action for the UF residential CLAS Computer Science Physics II check. It requires confirmation of the Spring 2027 UF application term independently of planned entry and keeps sending-school context separate from equivalency, credit and admission. [Student flow and evidence map](docs/product/user-job.md)

The independently reviewed candidate had no blocking defects. The builder and verifier each reported 20/20 Playwright tests on that candidate. The verifier also ran all nine outcome pairs for both course options at desktop and phone sizes. The existing audit covered 18 views at 390, 768 and 1440 CSS px with zero axe violations and zero horizontal overflow. The builder's regression run passed 291 Python tests and both export and Node smoke checks. [Receipts, commands, paired screenshots and local artifacts](docs/product/receipts.md)

After independent review, the unsupported-destination result gained directions for finding transfer advising. The final Playwright run passed 20/20 with the UCF recovery assertion. The budget passed at 5,630 of 5,635 product lines, all seven protected checksums matched, and the final local package matched all 12 assets and LICENSE. [Final Playwright log](build/product/verification.log) · [Phone journey trace](build/product/test-results/student-after-student-journey-390/trace.zip) · [Final packaged student page](build/product/package-check/build/pages.4npiPW/showcase/copilot/index.html)

Real screen-reader announcements remain unverified. Next, exercise result focus and spoken feedback with VoiceOver or NVDA using a complete plan and an unavailable result.

## Iteration 2 student experience

Open [the student check](showcase/copilot/index.html) or [the brand guide](showcase/copilot/brand/index.html) from disk. The desktop landing pairs the scope and illustration with the form. On a 390×844 phone the five collapsed pickers are each 44 px tall and the 46 px submit button ends at y=759. The illustration follows the form. Results lead with the next action and keep determinate prerequisite claims beside the dated UF source links.

The baseline uses Git archive `d0ac0b74c7717d9b3b01886577a0137cf74f0867`. The existing before and after goldens and the exported evidence bundle match that revision. The new checks pin the historical journeys to their original assets and exercise the current workflow independently. The [phone baseline](build/product/iteration-2/before-390.png) and [desktop baseline](build/product/iteration-2/before-1440.png) were captured before editing. Current [phone](showcase/copilot/goldens/390/iteration-2-default.png), [desktop](showcase/copilot/goldens/1440/iteration-2-default.png), [phone brand](showcase/copilot/goldens/390/iteration-2-brand.png) and [desktop brand](showcase/copilot/goldens/1440/iteration-2-brand.png) screenshots accompany the visual tests.

The three-width Chrome audit covered 24 views, all nine frozen outcomes at each width, empty search, unsupported plans, evidence citations, and the brand guide. It recorded zero axe violations and zero horizontal overflow. The corrupt-bundle probe also passed. Both export freshness checks, both Node smoke suites, 291 Python tests and the byte comparison of all 20 packaged assets plus LICENSE passed. The unchanged product-size gate fails at 6,045 physical lines across 37 files against the strict limit of fewer than 5,635. Its scanner counts 99 lines from splitting the 11,248-byte WOFF2 on line boundaries and 93 license lines. Maximum measured complexity was 10 in Python and 8 in JavaScript. [Audit](build/product/iteration-2/final-audit/audit.json) · [Python suite](build/product/iteration-2/unit.log) · [Package comparison](build/product/iteration-2/package.log) · [Budget](build/product/iteration-2/budget.json)

On this Mac, Chrome 158.0.8127.108 loaded 56,816 bytes from disk at baseline and 77,098 bytes for the candidate at each viewport, an increase of 20,282 bytes (+35.7%). The candidate loaded nine distinct local files including the 11,248-byte font, both original SVGs and the frozen evidence bundle. The measurement sums raw lengths of completed local file requests. Each size used one discarded warm-up and five fresh offline contexts with reduced motion, a buffered LCP observer installed before navigation, and a 750 ms observation window after the first picker became visible.

| Viewport | Baseline median LCP | Iteration 2 median LCP | Measured increase |
| --- | ---: | ---: | ---: |
| 1440×900 | 112 ms | 140 ms | +28 ms |
| 390×844 | 96 ms | 152 ms | +56 ms |

These local file measurements include normal machine-load variation. Hosted network transfer and field LCP remain unmeasured. [Baseline bytes and samples](build/product/iteration-2/before.json) · [Candidate bytes and samples](build/product/iteration-2/after.json) · [Measurement script](build/product/iteration-2/measure.cjs) · [Final desktop capture](build/product/iteration-2/after-1440.png) · [Final phone capture](build/product/iteration-2/after-390.png)

Reproduction from the worktree root uses the existing local dependencies and system Chrome.

```sh
out=build/product/iteration-2
mkdir -p "$out/baseline"
git archive d0ac0b74c7717d9b3b01886577a0137cf74f0867 showcase/copilot | tar -x -C "$out/baseline"
node "$out/measure.cjs" before "$out/baseline/showcase/copilot"
node "$out/measure.cjs" after showcase/copilot
node "$out/critic-probe.cjs" > "$out/critic-probe.json"
.github/ci/browser/node_modules/.bin/playwright test -c showcase/copilot/playwright.config.cjs --output=build/product/iteration-2/verified-traces
node showcase/copilot/browser-audit.mjs .github/ci/browser/node_modules/playwright .github/ci/browser/node_modules/axe-core '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome' "$out/final-audit"
node showcase/test.mjs
node showcase/explorer/test.mjs
python3 -B benchmarks/copilot/export_pilot.py --check
python3 -B showcase/export.py --check
python3 -B -m unittest discover -s tests
python3 -B scripts/check_product_budget.py --offline
python3 -B "$out/check-package.py"
shasum -a 256 -c build/product/pre-review-protected.sha256
git diff --check
```

The final run passed all 24 Playwright tests, including the original 20 scenarios. The current student journey checks return focus, separate scope labels, dated sources, and zero active animation under reduced motion. The keyboard path uses native controls. [Verification log](build/product/iteration-2/verified.log) · [Desktop journey trace](build/product/iteration-2/verified-traces/student-iteration-2-student-journey-1440/trace.zip) · [Phone journey trace](build/product/iteration-2/verified-traces/student-iteration-2-student-journey-390/trace.zip)

Next, resolve the 411-line gap to the permitted maximum of 5,634 with a separately scoped simplification. The post-critic cleanup removes the redundant font preload and changes the brand state specimen to “Prerequisite met.” The browser test checks that Figtree loads when opening the guide from disk. [Post-critic findings and disposition](docs/brand/receipts.md#post-critic-cleanup) VoiceOver and NVDA speech remain unverified.
