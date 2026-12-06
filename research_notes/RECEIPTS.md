# Research receipts (2026-12-06)

Base: detached at 9aca5ffb1f73a896cd0b04aa6ba738bbcbd66415 (verified `git rev-parse HEAD`; worktree started on 848ee7b, switched with `git switch --detach`).

Native invocation: the Skill tool exposes `anthropic-skills:deep-research` (listed in the available-skills block). I called it with Skill(skill="anthropic-skills:deep-research"); the tool receipt was "Launching skill: anthropic-skills:deep-research" and it returned the SKILL.md at the synced path named in the brief. Plain task text was not used as invocation. The slash form `/deep-research` is a user-typed shortcut; this agent cannot type it, the Skill tool is its equivalent.

Native foreground Agent children (subagent_type general-purpose, run_in_background=false, model: session default Sonnet 5.5 as inherited; per-child model not reported by the harness):
- ac3b15c6bbb3c2572 policy_sources (22 tool uses, 90,548 tokens)
- ad572d9cdadc43f47 cases_counterexamples (25 tool uses, 117,829 tokens)
- a0e4f492d17294114 evaluation_design (33 tool uses, 130,058 tokens)
- a58b8b2f94d62b493 report writer (7 tool uses, 92,049 tokens)
No second research round; no failed children; no alternate paid route.

Limits reported by children: FLDOE page HTTP 403 (no bypass); Wayback blocked; IRSC board minutes image-only (not OCR'd); web fetch returns summaries so quotes are tool-extracted; ALCE formulas not retrieved. No repo code edited.
