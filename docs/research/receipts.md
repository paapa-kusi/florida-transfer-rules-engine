# Research round receipts

Started December 8, 2026. The queue's published baseline is `09e0ff4`, including the catalog audit merged in PR #28. Each study uses its own assigned worktree. Provider and model below are the launch assignments. The executed model and independent defense receipts will be recorded when available.

Pinned protocol [research-depth](https://github.com/vtrivedy/skills/blob/0bfbf8cbc5f4f3d91c00c9a6d037879c20c8265b/skills/research-depth/SKILL.md).

| Report | Provider | Assigned model | Thread | Thread ID | Planned independent defense |
| --- | --- | --- | --- | --- | --- |
| selective-policy-prediction.md | Codex | `gpt-6.2-astra` | [Selective policy prediction](t3-thread://v2/f063e254-81ca-447d-a5bc-967c0f5354b8/thread:delegated-task:command%3Amcp%3Af04ef9a0-0c2e-47eb-8d23-782bad40bd47%3Adelegate-task%3A91dccb14-c224-4a9d-8862-fbb2ab784203) | `thread:delegated-task:command%3Amcp%3Af04ef9a0-0c2e-47eb-8d23-782bad40bd47%3Adelegate-task%3A91dccb14-c224-4a9d-8862-fbb2ab784203` | Claude, pending |
| scns-descriptor-audit.md | Claude | `claude-opus-5-5` | [SCNS descriptor audit](t3-thread://v2/f063e254-81ca-447d-a5bc-967c0f5354b8/thread:delegated-task:command%3Amcp%3Af04ef9a0-0c2e-47eb-8d23-782bad40bd47%3Adelegate-task%3A86d59320-0ece-4370-9e46-356c59ed2b37) | `thread:delegated-task:command%3Amcp%3Af04ef9a0-0c2e-47eb-8d23-782bad40bd47%3Adelegate-task%3A86d59320-0ece-4370-9e46-356c59ed2b37` | Gemini, pending |
| version-staleness.md | Gemini via Antigravity | `gemini-4-neon` | [Superseded policy decisions](t3-thread://v2/f063e254-81ca-447d-a5bc-967c0f5354b8/thread:delegated-task:command%3Amcp%3Af04ef9a0-0c2e-47eb-8d23-782bad40bd47%3Adelegate-task%3Affd85cc0-c621-4608-bac4-918b244b22ce) | `thread:delegated-task:command%3Amcp%3Af04ef9a0-0c2e-47eb-8d23-782bad40bd47%3Adelegate-task%3Affd85cc0-c621-4608-bac4-918b244b22ce` | Codex, pending |

A defense should reproduce the decisive number, assess whether cohort selection or prior exposure supplies the result, and check that the comparison uses the same eligible cases and scoring rules. A claim that fails this check stays out of the resume or README headline.

## Selective policy prediction

- Codex executed `gpt-6.2-astra`. The retrospective preregistration is `0ffddc9`, and the submitted result is `29351df`. The report and offline replay are in this branch. The coordinator reproduced eight rows and the binomial calculation.
- Claude executed `claude-opus-5-5` in [Defense 1 — Selective policy prediction](t3-thread://v2/f063e254-81ca-447d-a5bc-967c0f5354b8/thread:delegated-task:command%3Amcp%3Af04ef9a0-0c2e-47eb-8d23-782bad40bd47%3Adelegate-task%3A086ce5e3-21d0-48e0-b9de-2a3903089647). Its verdict was **revise (minor)** on `29351df`. The independent recount reproduced the central finding and every reported count. The coordinator applied all four requested revisions and replayed the defense script. Independent review covered consistency with the existing grades. The grades themselves received no new adjudication. [Defense and reproduction](selective-policy-prediction-defense.md)

## SCNS descriptor audit

- Claude executed `claude-opus-5-5`. The preregistration is `1f20dcb` and the submitted study is `4b4b7d0`. This branch preserves the report, aggregate results, and research scripts. The six parser and schema tests passed here. The author's local worktree retains the catalog prose, predictions, and adjudication files required for a full replay. [Study and reproduction](scns-descriptor-audit.md)
- Gemini 4 Neon was assigned to [Defense 2 — SCNS descriptor audit](t3-thread://v2/f063e254-81ca-447d-a5bc-967c0f5354b8/thread:delegated-task:command%3Amcp%3Af04ef9a0-0c2e-47eb-8d23-782bad40bd47%3Adelegate-task%3A4f416e81-990d-49fb-aae0-7ea6fc3b8b99). T3 reports the provider and assigned model and leaves the executed-model field empty. The verdict in `9351c84` is **revise** on `4b4b7d0`. The defense reproduced the primary result and verified the published catalog anomaly. The coordinator added a stricter input-masking rerun and a triage recount. [Defense](scns-descriptor-audit-defense.md)

## Superseded policy decisions

- Gemini 4 Neon was assigned to the study. T3 reports the provider and assigned model and leaves the executed-model field empty. The submitted study is `c2dfb731`. The coordinator checked the four data artifact hashes and replayed all five harness tests. [Study and reproduction](version-staleness.md)
- Codex executed `gpt-6.2-astra` in [Defense 3 — Superseded policy decisions](t3-thread://v2/f063e254-81ca-447d-a5bc-967c0f5354b8/thread:delegated-task:command%3Amcp%3A57045ef7-a4d5-4fd5-9980-d5d3e7664a34%3Adelegate-task%3Aeab4e8b0-4611-4bf7-9a67-a051476cd80b). Its verdict in `aebaf651` is **revise**. It reproduced all 156 guard outputs and the eight flags under the corpus-relative definition. The report incorporates its citation recount, timing limits, and distinction between source contradictions and missing support. [Defense](version-staleness-defense.md)
