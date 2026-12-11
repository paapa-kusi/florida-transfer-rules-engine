# 0015 · Retire the spent one-shot release harness

## Context

The 96-case experimental release consumed its single attempt during input validation. It sealed no predictions and produced no score. The student page, current typed evaluator, general scorer, and public course-ranking benchmark have no runtime dependency on the one-shot harness.

## Options considered

- Keep the adapter, bridge and release command callable from current main.
- Keep copies under an archive directory.
- Remove the runtime files and run their public regression fixtures at the last immutable release-capable revision.

## Hypothesis and decision

Retire the three runtime modules at their exact Git pin. Require the nine archived outputs and protected path checks to pass, run the retired regression tests from that pin, and retain native authority and scorer regressions in the live suite. Preserve the older development scorer projection because an existing pinned comparison and the active report timing job use it. Require net product size below the original 5,635-line inventory with unchanged product complexity ceilings.

Remove duplicate pilot and branding elements from the student page. Keep the evidence browser, scoped check, public source links and report links. Require their existing offline browser journey, citation, layout and accessibility checks to pass at every tested viewport. This is deletion of unused runtime and nonessential presentation, assessed by paired regression outcomes and exact inventory counts.

## Consequences

The old release procedure is a historical artifact. Its test replays use public fictional fixtures. The consumed attempt remains closed and its private packet stays out of the replay. A future benchmark freeze needs its own custody procedure.
