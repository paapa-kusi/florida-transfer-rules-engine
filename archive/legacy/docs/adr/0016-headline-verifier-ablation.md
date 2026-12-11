# 0016 · Measure a verifier gate without crediting unsupported coverage

## Context

The two local model baselines issued unsafe affirmatives on a previously graded development set. The current typed evaluator covers narrow Florida questions. Valid citations and plausible model prose alone do not establish that a claim is supported.

## Options considered

- Compare prompts or retrieval variants only.
- Let a retrieved citation or an LLM judge approve the raw prose.
- Require a typed proposition spanning the question and its scope. Confirm it with applicable deterministic evidence and render from the confirmed result. Withhold output if the proposition or decision cannot be established.

## Hypothesis and decision

Compare closed-book, naive BM25, hybrid BM25 plus Nomic and hybrid plus verifier. Use the same pinned Qwen and Llama tags, question cohorts, seed, temperature, output cap, and generation prompt for both retrieval arms. Hybrid uses the same five-passage budget. The verifier is applied to the same saved hybrid output without a second model call. Reuse the published development predictions for the unchanged baseline arms. Verify the prior held-out manifest and independent adjudication seal before running predictions. Assess the held-out references only after prediction outputs and gate rules are frozen.

Report full substantive accuracy, unsafe affirmatives, abstention rate, exact controlling-citation sets and released decision coverage. Use question-level Wilson intervals descriptively and source-group paired intervals for any improvement claim. Show both the number of withheld outputs and the coverage that can actually be assessed for safety. A suppressed answer does not provide evidence that the verifier would catch an error on a supported question. Preserve ungraded and failed outcomes. No retention decision follows from development data alone.

For the starting verifier, measure the published typed policy scope independently of the model. Treat any unsupported subject, term, or proposition as unassessed. Broader rules need an explicit source, typed conditions, and independent evaluation. Do not hard-code question IDs or grade by matching citations alone.

## Consequences

The experiment can establish a coverage limit and the observed rate of unsafe-affirmative emission. It may show a large cost in useful answers. Keep rule-scope, safety, and emitted accuracy visible separately.
