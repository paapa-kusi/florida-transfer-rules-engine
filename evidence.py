"""Three-valued operators for complete, missing and unknown evidence."""


def evidence_any(values):
    return True if True in values else (None if None in values else False)


def evidence_all(values):
    return False if False in values else (None if None in values else True)
