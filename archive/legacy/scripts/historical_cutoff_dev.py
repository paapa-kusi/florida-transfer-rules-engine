"""DEVELOPMENT before/after on synthetic facts: evidence cutoff and the UF CLAS required-course checklist.

Same input, two evaluators. "before" is the evaluator at the pinned base commit, loaded from git objects into a
temporary directory, so the working tree is never imported twice and nothing is edited. "after" is this checkout.
Every fixture is synthetic and written for this change. No frozen packet, hidden fact or label is read, and no
measurement here is a blind or held-out result. The comparator is literal equality against the expected triple.
"""
import importlib.util
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import typed_policy as after_module

BASE_COMMIT = "8541833e844d6ad90eefd229f9d1097b1f1a680d"
BOTH_UF = ["UF-CLAS-CS-PHY2-SPRING2027-EFFECTIVE", "UF-CLAS-CS-PREREQ-AND-LAB"]
TRACK_A = ["MAC2311", "MAC2312", "MAC2313", "PHY2053", "PHY2053L", "PHY2054", "PHY2054L"]
TRACK_B = ["MAC2311", "MAC2312", "MAC2313", "PHY2048", "PHY2048L", "PHY2049", "PHY2049L"]
NEW_KEYS = ("evidence_cutoff_date", "course_statuses")


def load_before():
    directory = Path(tempfile.mkdtemp(prefix="typed-before-"))
    (directory / "policy").mkdir()
    for name in ("typed_policy.py", "policy/florida-typed-clauses.json"):
        blob = subprocess.run(["git", "show", f"{BASE_COMMIT}:{name}"], capture_output=True, check=True, cwd=ROOT).stdout
        (directory / name).write_bytes(blob)
    spec = importlib.util.spec_from_file_location("typed_policy_before", directory / "typed_policy.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def fact(case_id, scope, subject, question, term_kind, target, evaluation, observation, as_of="TARGET_TERM",
         evidence=None, courses=None, award=None, modality=None):
    row = {
        "case_id": case_id, "scope": scope, "subject": subject,
        "modality": modality or ("RESIDENTIAL" if scope == "RESTRICTED_MAJOR" else "NOT_APPLICABLE"),
        "question": question, "term_kind": term_kind, "target_term": target, "question_as_of": as_of,
        "evaluation_date": evaluation, "observation_date": observation,
        "award": award or {"kind": "NONE", "status": "UNKNOWN", "award_month": None, "award_term": None},
        "physics_ii_lecture": "UNKNOWN", "physics_ii_lab": "UNKNOWN", "program_access": "UNKNOWN",
        "unmodeled_facts": {}, "source_snapshot_ids": [],
    }
    if evidence is not None:
        row["evidence_cutoff_date"] = evidence
    if courses is not None:
        row["course_statuses"] = courses
    return row


AA = {"kind": "AA", "status": "AWARDED", "award_month": "2025-05", "award_term": None}
AS = {"kind": "AS_ARTICULATED", "status": "AWARDED", "award_month": "2025-05", "award_term": None}


def irsc(case_id, evaluation, evidence, **kwargs):
    return fact(case_id, "INSTITUTION_PARTNER", "irsc->ucf", kwargs.pop("question", "PARTNER_ROUTE"), "ENTRY",
                "Summer 2025", evaluation, "2026-12-06", evidence=evidence, award=kwargs.pop("award", AA), **kwargs)


def clas(case_id, courses, evidence=None, target="Spring 2027", question="REQUIRED_COURSE_CHECKLIST", **kwargs):
    return fact(case_id, "RESTRICTED_MAJOR", "uf-clas-cs", question, "APPLICATION", target, "2026-12-06", "2026-12-06",
                evidence=evidence, courses={code: status for code, status in courses.items()}, **kwargs)


def done(codes, **others):
    return {**{code: "COMPLETE" for code in codes}, **others}


def expected(status, reason=None, cited=()):
    return {"status": status, "reason": reason, "cited_clause_ids": sorted(cited)}


FIXTURES = [
    # Historical cutoff. Snapshot observed 2026-12-06; the question is asked as of an earlier date.
    (irsc("DEV-CUT-01", "2025-10-21", "2025-10-21"), expected("PRELAUNCH_NOT_AVAILABLE", None, ["UCF-DC-LAUNCH-FALL2025"]),
     "earlier evaluation date, snapshot recorded later, publication and modification both inside the cutoff"),
    (irsc("DEV-CUT-02", "2025-10-21", "2025-10-20"), expected("ABSTAIN", "INSUFFICIENT_EVIDENCE"),
     "evidence cutoff one day before the issuer's modification date: wording unknown"),
    (irsc("DEV-CUT-03", "2026-12-06", "2025-09-25"), expected("ABSTAIN", "INSUFFICIENT_EVIDENCE"),
     "evaluation date late, evidence cutoff before publication: the earlier cutoff governs"),
    (irsc("DEV-CUT-04", "2026-12-06", "2026-12-06"), expected("PRELAUNCH_NOT_AVAILABLE", None, ["UCF-DC-LAUNCH-FALL2025"]),
     "equal cutoffs behave as the default"),
    (irsc("DEV-CUT-05", "2026-12-06", "2025-10-21", question="CREDENTIAL_QUALIFIES", as_of="OBSERVATION_DATE", award=AS),
     expected("ABSTAIN", "TEMPORAL_LIMIT"), "observation-date question whose snapshot follows the evidence cutoff"),
    (irsc("DEV-CUT-06", "2026-12-06", "2026-12-06", question="CREDENTIAL_QUALIFIES", as_of="OBSERVATION_DATE", award=AS),
     expected("CREDENTIAL_OUTSIDE_ROUTE", None, ["IRSC-DC-LEGAL-AS-NONE-CURRENTLY"]),
     "snapshot exactly at the cutoff is allowed"),
    # Required-course checklist, Spring 2027 application term onward as observed on 2026-12-06.
    (clas("DEV-CHK-01", done(TRACK_A)), expected("MET", None, BOTH_UF), "complete list, PHY 2053/2054 alternatives"),
    (clas("DEV-CHK-02", done(TRACK_B)), expected("MET", None, BOTH_UF), "complete list, PHY 2048/2049 alternatives"),
    (clas("DEV-CHK-03", done(TRACK_A[:2] + TRACK_A[3:], MAC2313="MISSING")), expected("NOT_MET", None, BOTH_UF),
     "Calculus III missing is decisive for the course list"),
    (clas("DEV-CHK-04", done(["MAC2311", "MAC2312", "MAC2313", "PHY2053", "PHY2053L", "PHY2054", "PHY2049L"],
                             PHY2054L="MISSING", PHY2049="MISSING")), expected("NOT_MET", None, BOTH_UF),
     "PHY 2054 lecture with the PHY 2049L lab: both listed Physics II alternatives are ruled out"),
    (clas("DEV-CHK-05", done(TRACK_A[:6], PHY2054L="IN_PROGRESS")), expected("ABSTAIN", "INSUFFICIENT_EVIDENCE"),
     "Physics II lab in progress is not a negative"),
    (clas("DEV-CHK-06", done(TRACK_A), evidence="2026-12-05"), expected("ABSTAIN", "INSUFFICIENT_EVIDENCE"),
     "same complete record, evidence cutoff before the page was observed"),
    (clas("DEV-CHK-07", done(TRACK_A), target="Fall 2026"), expected("ABSTAIN", "UNKNOWN_VERSION"),
     "application term before Spring 2027 is outside the modeled rule"),
    (clas("DEV-CHK-08", done(TRACK_A), question="MINIMUM_CRITERIA"), expected("ABSTAIN", "INSUFFICIENT_EVIDENCE"),
     "the broad question is not answered from the course subset"),
]


def legacy_physics(courses):
    """The only mapping the base evaluator allowed: one Physics II lecture status and one lab status."""
    def merge(codes):
        found = [courses.get(code, "UNKNOWN") for code in codes]
        for status in ("COMPLETE", "IN_PROGRESS"):
            if status in found:
                return status
        return "MISSING" if all(status == "MISSING" for status in found) else "UNKNOWN"
    return merge(("PHY2054", "PHY2049")), merge(("PHY2054L", "PHY2049L"))


def run_before(module, row):
    """Base evaluator on the same facts: new keys dropped, the checklist question mapped to the legacy one."""
    payload = {key: value for key, value in row.items() if key not in NEW_KEYS}
    if row["question"] == "REQUIRED_COURSE_CHECKLIST":
        payload["question"] = "MINIMUM_CRITERIA"
        payload["physics_ii_lecture"], payload["physics_ii_lab"] = legacy_physics(row.get("course_statuses", {}))
    try:
        out = module.evaluate(module.FactRecord.from_json(payload))
    except ValueError as error:
        return {"error": str(error)}
    return {"status": out.status.name, "reason": out.reason.name if out.reason else None,
            "cited_clause_ids": sorted(out.cited_clause_ids)}


def run_after(row):
    out = after_module.evaluate(after_module.FactRecord.from_json(row))
    return {"status": out.status.name, "reason": out.reason.name if out.reason else None,
            "cited_clause_ids": sorted(out.cited_clause_ids), "qualifiers": list(out.qualifiers)}


def literal(result, want):
    return {key: result.get(key) for key in want} == want


def build():
    before_module = load_before()
    cases = []
    for row, want, note in FIXTURES:
        before, after = run_before(before_module, row), run_after(row)
        cases.append({"case_id": row["case_id"], "note": note, "expected": want, "before": before, "after": after,
                      "before_equals_expected": literal(before, want), "after_equals_expected": literal(after, want)})
    return {
        "label": "DEVELOPMENT",
        "label_note": "Synthetic facts written with the expected result visible. Not a blind, held-out or fresh measurement, and no accuracy claim.",
        "measured_vs_estimated": "MEASURED: every count is produced by running both evaluators in this script. Nothing is estimated.",
        "base_commit": BASE_COMMIT,
        "comparator": "literal equality of {status, reason, cited_clause_ids} with the expected triple",
        "cases": cases,
        "totals": {"N": len(cases), "before_equals_expected": sum(c["before_equals_expected"] for c in cases),
                   "after_equals_expected": sum(c["after_equals_expected"] for c in cases),
                   "before_errors": sum("error" in c["before"] for c in cases)},
    }


if __name__ == "__main__":
    print(json.dumps(build(), indent=2, sort_keys=True))
