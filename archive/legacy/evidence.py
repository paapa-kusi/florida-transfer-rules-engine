"""Shared condition matching and three-valued evidence evaluation."""

ANY = object()


def matches(pattern, facts):
    return len(pattern) == len(facts) and all(expected is ANY or expected == actual for expected, actual in zip(pattern, facts))


def decide(rows, *facts):
    """Return the first matching outcome. An ANY cell leaves that fact unconstrained."""
    return next(outcome for pattern, outcome in rows if matches(pattern, facts))


# The legacy cohorts can report a transition referral. The typed application-term
# rule never enables that branch.
def prerequisite_state(completion, *, transition=False, other_prerequisites=None):
    return decide((
        ((True, ANY, ANY), "complete"),
        ((None, ANY, ANY), "unknown"),
        ((False, True, True), "review"),
        ((False, True, None), "other-unknown"),
        ((False, ANY, ANY), "missing"),
    ), completion, transition, other_prerequisites)


def irsc_excludes_credential(credential):
    return credential in ("as-articulated", "as-other")


def evidence_at_least(values, minimum):
    values = tuple(values)
    confirmed = values.count(True)
    if confirmed >= minimum:
        return True
    return False if confirmed + values.count(None) < minimum else None


def evidence_any(values):
    return evidence_at_least(values, 1)


def evidence_all(values):
    values = tuple(values)
    return evidence_at_least(values, len(values))


def requirement_states(requirements, completed, *, minimums=None):
    """Evaluate groups of required components and the count needed for each requirement."""
    minimums = {} if minimums is None else minimums
    return {name: evidence_at_least((evidence_all(completed(code) for code in group) for group in groups),
                                    minimums.get(name, 1))
            for name, groups in requirements}
