# Transfer Copilot handoff

The UF prerequisite workflow shipped in PR #25. The [public Pages site](https://paapa-kusi.github.io/florida-transfer-rules-engine/showcase/copilot/) is an evidence browser. It filters published passages and shows a fixed transfer example. The student page includes an offline [Physics II prerequisite check](docs/copilot/uf-student-check.md) generated from the typed verifier. The legacy CLI and static explorer replay scoped decisions and historical examples.

## Architecture and current workflow

- `typed_policy.py` and the policy registry govern scope, term, cutoff, and controlling evidence. `copilot/verification.py` translates those decisions and citations for Copilot.
- `copilot.ask` takes a typed JSON fact with a pinned local Ollama model. It runs the verifier first. The model can suppress a verified answer by failing to select controlling evidence.
- `copilot/retrieval.py` and `copilot/course_eval.py` contain retrieval and evaluation utilities. The public evidence browser uses exported benchmark passages. These utilities do not establish actual credit awards.

The CLI runs from a fresh clone with `python3 -B app.py florida-clas-pair`. It uses a hypothetical input. Open `showcase/copilot/index.html` to run the scoped prerequisite check from a fresh clone. The local model flow has additional setup. See the [release baseline](docs/copilot/release-baseline.md) for measurements and proof.

## Open queue

1. Extend the bounded student workflow to additional verified questions. Maintain separate credit, prerequisite, and admission scopes.
2. Admit dated university mappings and catalog descriptions with disjoint institutions before training or reporting held-out equivalency metrics. The Alienware training environment works. The [source audit](docs/copilot/equivalency-data-gaps.md) records the remaining data blockers.
3. Score accuracy, unsafe affirmatives, exact citations, edition validity, and appropriate abstention against independent held-out references. The [Qwen/Llama development grades](docs/copilot/qa-7b-8b-development.md) and [completed Gemini statute diagnostic](docs/copilot/alienware-inference.md#statute-only-development-diagnostic) have different cohorts.
4. The active LOC gate passes after retiring the spent release harness. Keep native validation live and preserve the pinned [retired release regressions](docs/copilot/retired-release.md). Verify privacy, keyboard and mobile accessibility, failure handling, and end-to-end latency as coverage expands. Track [the competition](docs/competitive.md) and release only measured improvements.

The earlier 96-case release stopped at coursework schema validation before sealing predictions or opening gold. Its attempt remains consumed. The preserved handoff contains paths relative to its former location at the repository root. [Archived outcome](archive/overnight/outcome.md) · [Previous handoff](archive/overnight/pre-copilot-handoff.md)

## Student-first redesign handoff

The local student page leads with a next action for the UF residential CLAS Computer Science Physics II check. It requires confirmation of the Spring 2027 UF application term independently of planned entry and keeps sending-school context separate from equivalency, credit and admission. [Student flow and evidence map](docs/product/user-job.md)

The independently reviewed candidate had no blocking defects. The builder and verifier each reported 20/20 Playwright tests on that candidate. The verifier also ran all nine outcome pairs for both course options at desktop and phone sizes. The existing audit covered 18 views at 390, 768 and 1440 CSS px with zero axe violations and zero horizontal overflow. The builder's regression run passed 291 Python tests and both export and Node smoke checks. [Receipts, commands, paired screenshots and local artifacts](docs/product/receipts.md)

After independent review, the unsupported-destination result gained directions for finding transfer advising. The final Playwright run passed 20/20 with the UCF recovery assertion. The budget passed at 5,630 of 5,635 product lines, all seven protected checksums matched, and the final local package matched all 12 assets and LICENSE. [Final Playwright log](build/product/verification.log) · [Phone journey trace](build/product/test-results/student-after-student-journey-390/trace.zip) · [Final packaged student page](build/product/package-check/build/pages.4npiPW/showcase/copilot/index.html)

Real screen-reader announcements remain unverified. Next, exercise result focus and spoken feedback with VoiceOver or NVDA using a complete plan and an unavailable result.
