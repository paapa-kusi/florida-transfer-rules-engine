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
