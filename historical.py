"""Bounded Cal-GETC policy fixture; no official course or student records."""

from types import MappingProxyType

ACTIVE_CUTOFF = (2025, 3)
TERM_NAMES = {1: "Spring", 2: "Summer", 3: "Fall", 4: "Winter"}
SCOPE = "One course's contribution to one Cal-GETC area only; not certification or admission."
HISTORICAL_POLICY = MappingProxyType({
    "id": "icas-calgetc-v1.4-10.2.1",
    "publisher": "Intersegmental Committee of the Academic Senates (ICAS)",
    "version": "1.4",
    "section": "§10.2(1)",
    "url": "https://icas-ca.org/wp-content/uploads/2026/07/Cal-GETC_Standards_1v4_Final_r.pdf#page=32",
    "summary": (
        "A course completed before Fall 2025 with IGETC approval can contribute to the "
        "same Cal-GETC area even when the course is no longer active in ASSIST."
    ),
    "provenance": "official policy text; course and completion evidence are synthetic",
})
COURSE = MappingProxyType({
    "id": "SMC-DEMO-101",
    "completed_term": (2024, 1),
    "grade": "B",
})


def evaluate_course(course, approved_areas, target_area, *, currently_active):
    """Evaluate an already-passing synthetic course against this exception only."""
    year, term = course["completed_term"]
    if course["completed_term"] >= ACTIVE_CUTOFF:
        verdict = ("Does not establish area", "The term is not before Fall 2025.")
    elif approved_areas is None:
        verdict = ("Insufficient evidence", "Historical IGETC approval has not been established.")
    elif target_area not in approved_areas:
        verdict = ("Does not establish area", "The supplied IGETC approval does not map to this area.")
    else:
        verdict = ("Contributes", "The documented historical approval matches the target area. Current listing activity is not required by this exception.")
    status, reason = verdict
    return {
        "status": status,
        "reason": reason,
        "policy": dict(HISTORICAL_POLICY),
        "target_area": target_area,
        "approval": {
            "approved_areas": list(approved_areas) if approved_areas is not None else None,
            "provenance": "synthetic historical approval fixture",
        },
        "course": {
            "id": course["id"],
            "term": f"{TERM_NAMES[term]} {year}",
            "grade": course["grade"],
            "currently_active_in_assist": currently_active,
            "provenance": "synthetic",
        },
    }


def historical_demo():
    return {
        "scope": SCOPE,
        "cases": {
            name: evaluate_course(COURSE, areas, "4", currently_active=False)
            for name, areas in {"matching": ("4",), "missing": None, "mismatched": ("3",)}.items()
        },
    }
