"""Explain a narrow Florida transfer policy snapshot, not student admission."""

from datetime import date
import json
from pathlib import Path

SNAPSHOT = "2026-12-03"
SCOPE = (
    "Official Florida and UF rules, verified in a 2026-12-03 snapshot. Hypothetical "
    "Santa Fe College applicant inputs. Not an admission, credit, or advising decision."
)
SOURCE_FILE = Path(__file__).resolve().parent / "policy/florida-sources.json"
PROGRAMS = {
    "economics": ("UF Economics · CLAS", "uf-clas-economics"),
    "engineering-cs": ("UF Computer Science · Engineering", "uf-cise-cps"),
}
ECO = (
    ("ECO 2013 · Macroeconomics", ("ECO2013",)),
    ("ECO 2023 · Microeconomics", ("ECO2023",)),
    ("MAC 2233 or MAC 2311 · Calculus", ("MAC2233", "MAC2311")),
    ("STA 2023 · Statistics", ("STA2023",)),
)
CPS = ("MAC2311", "MAC2312", "MAC2313", "PHY2048", "PHY2049")
STATE_SOURCES = ["fl-statute-1007-23", "fldoe-2plus2", "santa-fe-articulation"]
LETTER_GRADES = frozenset(("A", "A-", "B+", "B", "B-", "C+", "C", "C-", "D+", "D", "D-", "F"))
AT_LEAST_C = frozenset(("A", "A-", "B+", "B", "B-", "C+", "C"))


def source_registry():
    with SOURCE_FILE.open(encoding="utf-8") as handle:
        return json.load(handle)


def _fact(records, code, good):
    grade = records.get(code)
    if grade is None or (grade not in LETTER_GRADES and grade != "not-completed"):
        return None
    return grade in good


def _any(values):
    return True if True in values else (None if None in values else False)


def _all(values):
    return False if False in values else (None if None in values else True)


def _check(label, outcome, detail=""):
    return {"label": label, "status": {True: "Met", False: "Not met", None: "Unknown"}[outcome], "detail": detail}


def audit(program, aa_awarded, records, as_of=SNAPSHOT):
    """Check statewide A.A. coverage and selected major criteria independently."""
    if program not in PROGRAMS:
        raise ValueError("Program is outside this policy freeze.")
    if aa_awarded is not None and type(aa_awarded) is not bool:
        raise ValueError("A.A. evidence must be true, false, or unknown.")
    if date.fromisoformat(as_of).isoformat() != as_of:
        raise ValueError("Use an ISO date.")
    name, major_source = PROGRAMS[program]
    result = {
        "origin": "Santa Fe College",
        "destination": name,
        "snapshot": SNAPSHOT,
        "as_of": as_of,
        "statewide": {"sources": STATE_SOURCES},
        "screen": {"sources": [major_source], "checks": []},
        "admission": {
            "status": "Not determined",
            "reason": "The statewide route is not a promise of UF or a named major. These selected checks cannot determine admission.",
        },
    }
    statewide, screen = result["statewide"], result["screen"]
    if as_of != SNAPSHOT:
        for part in (statewide, screen):
            part.update(status="Outside verified snapshot",
                        reason="Only the documented snapshot date is supported; no historical or prospective rule was inferred.")
        return result
    statewide["status"], statewide["reason"] = {
        True: ("Applies", "The hypothetical Santa Fe A.A. is awarded. The Florida route is to one state university, subject to statutory exceptions."),
        False: ("Not established", "The hypothetical A.A. is not yet awarded, so this A.A.-based guarantee is not established."),
        None: ("Insufficient evidence", "Whether the hypothetical A.A. was awarded is unknown."),
    }[aa_awarded]

    if program == "economics":
        # A transcript course-presence check, not grades, attempts, or accepted transfer credit.
        outcomes = [_any([_fact(records, code, LETTER_GRADES - {"F"}) for code in alternatives])
                    for _, alternatives in ECO]
        screen["checks"] = [_check(label, outcome) for (label, _), outcome in zip(ECO, outcomes)]
        screen["reason"] = (
            "Only the listed course-presence check. The published typical competitive benchmarks are "
            "3.0 overall and 3.0 across prerequisite attempts; this demo does not evaluate them or approve transfer credit."
        )
    else:
        hits = [_fact(records, code, AT_LEAST_C) for code in CPS]
        met, unknown = hits.count(True), hits.count(None)
        count = True if met >= 3 else (False if (met + unknown) < 3 else None)
        physics_lab = _all([_fact(records, code, AT_LEAST_C) for code in ("PHY2048", "PHY2048L")])
        outcomes = [count, physics_lab]
        screen["checks"] = [
            _check("Three listed tracking courses at C or better", count,
                   f"{met} confirmed, {unknown} without conclusive evidence; lab not counted as a separate tracking course."),
            _check("PHY 2048 + PHY 2048L · Physics I and lab", physics_lab),
        ]
        screen["reason"] = (
            "Only the two sample application checks, with no alternative equivalencies inferred. "
            "State-college programming is not counted. Matriculation, attempt limits, "
            "tracking GPA and other requirements are outside this screen."
        )
    screen["status"] = {
        True: "Selected check met",
        False: "Selected check not met",
        None: "Insufficient evidence",
    }[_all(outcomes)]
    return result


# Expectations are entered independently of the evaluator from the cited conditions.
# Records are hypothetical. This is a policy regression suite, not actual admissions outcomes.
_ECON_OK = {"ECO2013": "B", "ECO2023": "B", "MAC2233": "B", "STA2023": "A"}
_CPS_OK = {"MAC2311": "B", "MAC2312": "A", "PHY2048": "C", "PHY2048L": "C"}
SCENARIOS = {
    "econ-complete": ("Economics · courses present", "economics", True, _ECON_OK, SNAPSHOT),
    "econ-calculus-alternate": ("Economics · accepted calculus alternative", "economics", True,
        {**_ECON_OK, "MAC2233": "not-completed", "MAC2311": "B"}, SNAPSHOT),
    "econ-stats-missing": ("Economics · statistics not completed", "economics", True,
        {**_ECON_OK, "STA2023": "not-completed"}, SNAPSHOT),
    "econ-stats-unknown": ("Economics · statistics evidence unknown", "economics", None,
        {**_ECON_OK, "STA2023": None}, SNAPSHOT),
    "cps-check-met": ("Engineering CS · application slice met", "engineering-cs", True, _CPS_OK, SNAPSHOT),
    "cps-lab-failed": ("Engineering CS · physics lab below C", "engineering-cs", True,
        {**_CPS_OK, "PHY2048L": "D"}, SNAPSHOT),
    "cps-lab-unknown": ("Engineering CS · physics lab evidence unknown", "engineering-cs", True,
        {**_CPS_OK, "PHY2048L": None}, SNAPSHOT),
    "cps-too-few": ("Engineering CS · programming does not close tracking gap", "engineering-cs", True,
        {**_CPS_OK, "MAC2312": "D", "MAC2313": "not-completed", "PHY2049": "not-completed", "COP3502C": "A"}, SNAPSHOT),
    "cps-aa-not-awarded": ("Engineering CS · A.A. not awarded yet", "engineering-cs", False, _CPS_OK, SNAPSHOT),
    "other-date": ("Policy date not verified", "economics", True, _ECON_OK, "2026-12-02"),
}
EXPECTED = {
    "econ-complete": ("Applies", "Selected check met"),
    "econ-calculus-alternate": ("Applies", "Selected check met"),
    "econ-stats-missing": ("Applies", "Selected check not met"),
    "econ-stats-unknown": ("Insufficient evidence", "Insufficient evidence"),
    "cps-check-met": ("Applies", "Selected check met"),
    "cps-lab-failed": ("Applies", "Selected check not met"),
    "cps-lab-unknown": ("Applies", "Insufficient evidence"),
    "cps-too-few": ("Applies", "Selected check not met"),
    "cps-aa-not-awarded": ("Not established", "Selected check met"),
    "other-date": ("Outside verified snapshot", "Outside verified snapshot"),
}


def parse_course_facts(program, facts):
    allowed = (
        {code for _, codes in ECO for code in codes} if program == "economics"
        else set(CPS) | {"PHY2048L", "COP3502C"}
    )
    records = {}
    for fact in facts:
        raw_code, delimiter, raw_grade = fact.partition("=")
        if not delimiter or not raw_code.strip() or not raw_grade.strip():
            raise ValueError("each fact must use expected CODE=GRADE format")
        code, grade = raw_code.strip().replace(" ", "").upper(), raw_grade.strip().upper()
        if code not in allowed:
            raise ValueError(f"course code is outside the {program} screen")
        if code in records:
            raise ValueError(f"duplicate fact for {code}")
        if grade in LETTER_GRADES:
            records[code] = grade
        elif grade in {"NOT-COMPLETED", "UNKNOWN"}:
            records[code] = "not-completed" if grade == "NOT-COMPLETED" else None
        else:
            raise ValueError(f"unsupported grade for {code}; use a supported letter grade, not-completed, or unknown")
    return records


def custom_audit(program, aa_awarded, facts, as_of=SNAPSHOT):
    if program not in PROGRAMS:
        raise ValueError("Program is outside this policy freeze.")
    records = parse_course_facts(program, facts)
    result = audit(program, aa_awarded, records, as_of)
    registry = source_registry()
    referenced = [*result["statewide"]["sources"], *result["screen"]["sources"]]
    return {
        **result,
        "scope": SCOPE,
        "input": {"aa_awarded": aa_awarded, "courses": records},
        "sources": {key: registry[key] for key in referenced},
    }


def public_outcomes():
    with SOURCE_FILE.with_name("uf-transfer-outcomes.json").open(encoding="utf-8") as handle:
        report = json.load(handle)
    counts = [report[k] for k in ("enrolled", "admitted", "applicants")]
    if any(type(n) is not int or n < 0 for n in counts) or sorted(counts) != counts or counts[-1] == 0:
        raise ValueError("Inconsistent published outcome counts.")
    return report


def demo():
    outcomes = {}
    actual_hits = baseline_hits = 0
    for identifier, (label, program, awarded, records, as_of) in SCENARIOS.items():
        result = audit(program, awarded, records, as_of)
        expected = EXPECTED[identifier]
        actual = (result["statewide"]["status"], result["screen"]["status"])
        # Deliberately naive comparator: apply the same A.A. flag as the major
        # prerequisite verdict, with no course evidence or effective-date scope.
        baseline = {
            True: ("Applies", "Selected check met"),
            False: ("Not established", "Selected check not met"),
            None: ("Insufficient evidence", "Insufficient evidence"),
        }[awarded]
        actual_hits += actual == expected
        baseline_hits += baseline == expected
        outcomes[identifier] = {
            **result, "label": label, "input": {"aa_awarded": awarded, "courses": records},
            "comparison": {"expected": expected, "aa_only": baseline},
        }
    return {
        "scope": SCOPE,
        "sources": source_registry(),
        "public_outcomes": public_outcomes(),
        "cases": outcomes,
        "evaluation": {
            "cases": len(EXPECTED), "scope_separated_matches": actual_hits, "aa_only_matches": baseline_hits,
            "metric": "Exact two-part match against manually specified source-derived expectations for curated hypothetical cases.",
            "baseline": "A deliberately naive A.A.-only comparator copies the A.A. outcome into the separate program check.",
        },
    }
