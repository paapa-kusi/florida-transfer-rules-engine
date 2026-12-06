"""Three-valued operators for complete, missing and unknown evidence."""


def evidence_any(values):
    return True if True in values else (None if None in values else False)


def evidence_all(values):
    return False if False in values else (None if None in values else True)


def requirement_states(requirements, completed):
    """Resolve each requirement from its alternative groups of required components."""
    return {name: evidence_any([evidence_all([completed(code) for code in group]) for group in groups])
            for name, groups in requirements}
