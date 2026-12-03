"""Invented rules and case assertions. No official text or student records."""

from datetime import date

from audit import Edge, Question


ORIGIN = "SMC"
CAMPUS = "Berkeley"
COLLEGE = "Letters-and-Science"
LEGACY_COLLEGE = "Legacy-college"
RECEIVING = (CAMPUS, COLLEGE)
START = date(2025, 1, 1)
BEFORE = date(2025, 8, 31)
BOUNDARY = date(2025, 9, 1)
CONFLICT = date(2025, 10, 1)
CONFLICT_END = date(2025, 10, 2)
SOURCE = "synthetic:fixtures.py"

EDGES = (
    Edge("breadth-old", RECEIVING, "breadth", "legacy-only",
         START, BOUNDARY, SOURCE, "1"),
    Edge("breadth-new", RECEIVING, "breadth", "calgetc-or-eligible-legacy",
         BOUNDARY, None, SOURCE, "2"),
    Edge("breadth-alternate", RECEIVING, "breadth", "legacy-only",
         CONFLICT, CONFLICT_END, SOURCE, "conflict-1"),
    Edge("origin-scheme", (ORIGIN,), "catalog", "legacy-if-continuous",
         BOUNDARY, None, SOURCE, "1"),
    Edge("breadth-legacy-college", (CAMPUS, LEGACY_COLLEGE), "breadth", "legacy-only",
         BOUNDARY, None, SOURCE, "1"),
)

# Expected IDs are fixed labels, independent of either retrieval implementation.
QUESTIONS = {
    "Which Berkeley Letters-and-Science breadth policy applied on 2025-08-31?": (
        Question(RECEIVING, "breadth", BEFORE), ["breadth-old"],
    ),
    "Which Berkeley Letters-and-Science breadth policy applied on 2025-09-01?": (
        Question(RECEIVING, "breadth", BOUNDARY), ["breadth-new"],
    ),
    "Which Berkeley Letters-and-Science breadth policies applied on 2025-10-01?": (
        Question(RECEIVING, "breadth", CONFLICT), ["breadth-alternate", "breadth-new"],
    ),
    "Which Berkeley Letters-and-Science breadth policy applied on 2025-10-02?": (
        Question(RECEIVING, "breadth", CONFLICT_END), ["breadth-new"],
    ),
    "Which SMC catalog policy applied on 2025-09-01?": (
        Question((ORIGIN,), "catalog", BOUNDARY), ["origin-scheme"],
    ),
}

# Tuple order matches the audit inputs after the graph.
CASES = {
    "before": (BEFORE, ORIGIN, CAMPUS, COLLEGE, "legacy", "no"),
    "legacy-college-before": (BEFORE, ORIGIN, CAMPUS, LEGACY_COLLEGE, "legacy", "no"),
    "boundary": (BOUNDARY, ORIGIN, CAMPUS, COLLEGE, "legacy", "no"),
    "continuity": (BOUNDARY, ORIGIN, CAMPUS, COLLEGE, "legacy", "yes"),
    "new-certification": (BOUNDARY, ORIGIN, CAMPUS, COLLEGE, "calgetc", "unknown"),
    "unknown-continuity": (BOUNDARY, ORIGIN, CAMPUS, COLLEGE, "legacy", "unknown"),
    "missing-origin": (BOUNDARY, "Other-origin", CAMPUS, COLLEGE, "legacy", "yes"),
    "conflict": (CONFLICT, ORIGIN, CAMPUS, COLLEGE, "legacy", "yes"),
    "other-campus": (BOUNDARY, ORIGIN, "Other-campus", COLLEGE, "calgetc", "unknown"),
    "other-college": (BOUNDARY, ORIGIN, CAMPUS, "Other-college", "calgetc", "unknown"),
    "legacy-college": (BOUNDARY, ORIGIN, CAMPUS, LEGACY_COLLEGE, "legacy", "unknown"),
}
