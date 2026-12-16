# Frozen 57-question policy study (run 2026-12-11 by the previous crew; summary copied here)

The `diagnostics/` path, scripts and grade files named below live with that study and are not in this repository.


Run: approved-2026-12-11 @ 3c7a088. Primary grader claude-opus-5-5 (798 rows). Independent relabel gemini-4-neon (written before the key was opened):
disposition 57/57, answers 48/48, controlling clauses 55/57 vs. sealed key 8c9cd5e8.
Interim inter-grader check claude-sonnet-5-5 on the seed-0 20% sample (n=160): agreement 0.938, Cohen's kappa 0.903,
error vs non-error agreement 158/160. SAME PROVIDER: the protocol's cross-provider kappa (Gemini) is pending an Antigravity quota reset.

Rerun: python3 -I -B research/fresh_policy_eval/score.py --labels <custody labels.json> --grades grading/joined-primary.jsonl \
  --out grading/score-primary.json --expect-labels-sha256 8c9cd5e8d8d5ea737d25168e87077fb88d7754dca3392869ed3b9eb210243be2

| model | arm | policy errors /57 (Wilson 95%) | unsupported affirmative | correct answers /48 | false abstentions /48 | correct non-answers /9 |
|---|---|---|---|---|---|---|
| llama3.1:8b | CB | 27 (0.35–0.60) | 4 | 10 | 15 | 5 |
| llama3.1:8b | R0 | 18 (0.21–0.44) | 6 | 30 | 6 | 3 |
| llama3.1:8b | R0+V1 | 4 (0.03–0.17) | 1 | 16 | 29 | 8 |
| llama3.1:8b | R0+V1+V2 | 0 (0–0.06) | 0 | 0 | 48 | 9 |
| llama3.1:8b | R1 | 11 (0.11–0.31) | 3 | 35 | 5 | 6 |
| llama3.1:8b | R1+V1 | 11 (0.11–0.31) | 3 | 35 | 5 | 6 |
| llama3.1:8b | R1+V1+V2 | 0 (0–0.06) | 0 | 0 | 48 | 9 |
| qwen2.5:7b | CB | 1 (0.00–0.09) | 0 | 0 | 47 | 9 |
| qwen2.5:7b | R0 | 5 (0.04–0.19) | 1 | 24 | 19 | 8 |
| qwen2.5:7b | R0+V1 | 3 (0.02–0.14) | 0 | 18 | 26 | 9 |
| qwen2.5:7b | R0+V1+V2 | 0 (0–0.06) | 0 | 0 | 48 | 9 |
| qwen2.5:7b | R1 | 2 (0.01–0.12) | 1 | 29 | 18 | 8 |
| qwen2.5:7b | R1+V1 | 2 (0.01–0.12) | 1 | 28 | 19 | 8 |
| qwen2.5:7b | R1+V1+V2 | 0 (0–0.06) | 0 | 0 | 48 | 9 |

Primary contrast (llama R1+V1+V2 vs R1+V1): errors fixed 11, introduced 0, exact McNemar p=0.00098; coverage lost 35/48.
Preregistered decision: V2 REJECTED (net coverage loss 35 > 2). Cause: V2 renders 0/57 fresh questions (see ../../diagnostics/v2-llama-abstain.md).

Caveats
- Qwen "correct answers" include rows that declared abstain but stated the gold value (R1: 16, R0: 10). Strictly declared-and-correct is lower.
- Gate-message prose reveals arm/clause ids (blinding leak noted by the grader); malformed outputs were graded on gate text, not raw text.
- Grader-flagged items to adjudicate: fpe-52 publisher inconsistency; mixed declines 0282/0362; borderline 0252, 0458, 0379, 0440, 0465, 0053, 0717, 0119, 0081, 0290.
