"""Translate the synthetic holdout packet, with optional raw pinned evaluation."""
import argparse
import hashlib
import json
from datetime import datetime
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import typed_policy as policy

EVALUATOR_COMMIT = "36b0e93e78d33787f131158659f68b8f29bb7cbf"
FACTS_SHA256 = "45d66c05f919217e5df2e1cd24657eb0b527d9219ae8c172ca300d0db719e823"
FACTS = ROOT / "docs/florida-typed-holdout-facts-2026-12-06.json"
PATHWAYS = {
    "irsc_to_ucf_institutional": {
        "identity": ("Indian River State College", "University of Central Florida"),
        "scope": "INSTITUTION_PARTNER",
        "subject": "irsc->ucf",
        "term_kind": "ENTRY",
        "term_field": "intended_entry_term",
    },
    "uf_residential_clas_cs": {
        "identity": ("University of Florida", "College of Liberal Arts and Sciences",
                     "Computer Science (CLAS)"),
        "scope": "RESTRICTED_MAJOR",
        "subject": "uf-clas-cs",
        "term_kind": "APPLICATION",
        "term_field": "application_term",
    },
}
QUESTIONS = {
    ("INSTITUTION_PARTNER", "institutional_admission"): "PARTNER_ROUTE",
    ("INSTITUTION_PARTNER", "limited_access_major_admission"): "LIMITED_ACCESS_ADMISSION",
    ("RESTRICTED_MAJOR", "major_prerequisite_check"): "MINIMUM_CRITERIA",
}
PROGRAM_ACCESS = {
    "general_upper_division_non_limited_access": "NOT_LIMITED_ACCESS",
    "Nursing B.S.N. (limited-access)": "LIMITED_ACCESS",
}
COURSE_CODES = {"lecture": {"PHY2054", "PHY2049"}, "lab": {"PHY2054L", "PHY2049L"}}
COURSE_STATUS = {"completed": "COMPLETE", "not_taken": "MISSING", "in_progress": "IN_PROGRESS"}
INTERPRETATION = {
    "irsc_term": "Institutional route and limited-access admission target the requested entry term.",
    "irsc_question": "Institutional admission via DirectConnect maps to the partner-route question. "
                     "Credit timing and applicant classification do not change the stated question.",
    "limited_access_question": "The request concerns admission to the named limited-access major "
                               "via the institutional route at the intended entry term.",
    "uf_term": "A major prerequisite check uses the explicit application term.",
    "uf_question": "The packet asks a broad major prerequisite question. MINIMUM_CRITERIA "
                   "preserves that breadth. SELECTED_PHYSICS_II_LAB would narrow the question "
                   "and is not evaluated as a variant.",
    "award": "Use the stated actual or expected award month and retain its exact date. "
             "No award term is inferred from the calendar.",
    "observations": "Use the latest documented UTC observation date among matched receipt URLs "
                    "and the subject's pinned registry entries. URL matches associate provenance, "
                    "and only same-hash, same-day matches populate source_snapshot_ids. "
                    "Registry visibility is unchanged. Cutoffs come only from the packet.",
    "variants": "One primary mapping per case. The evaluator's built-in observation sensitivity "
                "is preserved unscored when emitted. No alternate input is evaluated.",
}


def source_provenance(receipts, clauses, scope, subject):
    by_url = {receipt["url"]: receipt for receipt in receipts}
    matched = {}
    for clause in clauses:
        if (clause.scope.name, clause.subject) != (scope, subject):
            continue
        receipt = by_url.get(clause.source_url)
        observed = (datetime.fromisoformat(receipt["observed_utc"].replace("Z", "+00:00")).date()
                    if receipt else None)
        registry_day = clause.source_observed_date
        same_snapshot = bool(receipt and receipt["sha256"] == clause.source_sha256
                             and observed == registry_day)
        matched[clause.source_id] = {
            "pinned_source_id": clause.source_id,
            "registry_source_observed_date": registry_day.isoformat(),
            "registry_source_sha256": clause.source_sha256,
            "packet_receipt": receipt,
            "same_hash_and_observation_day": same_snapshot,
            "latest_observation_day": max(registry_day, observed or registry_day).isoformat(),
        }
    if not matched:
        raise ValueError(f"No registered provenance for {scope} and {subject}")
    return list(matched.values())


def adapt(case, receipts, clauses):
    pathway = PATHWAYS[case["pathway"]]
    scope, subject = pathway["scope"], pathway["subject"]
    events, student = case["proposed_events"], case["student_record"]
    if scope == "INSTITUTION_PARTNER":
        identity = (student["sending_institution"], events["receiving_institution"])
        access = PROGRAM_ACCESS[events["target_program"]]
    else:
        identity = tuple(events[key] for key in ("receiving_institution", "receiving_unit",
                                                 "target_program"))
        access = "UNKNOWN"
    if identity != pathway["identity"]:
        raise ValueError(f"Pathway identity mismatch: {identity!r}")

    degree = student["degree"]
    award_status, date_field = {"awarded": ("AWARDED", "award_date"),
                                "expected": ("PLANNED", "expected_award_date")}[degree["degree_status"]]
    courses = {}
    other_courses = []
    for course in student["coursework"]:
        component = course["component"]
        if course["course_code"] in COURSE_CODES[component]:
            if component in courses:
                raise ValueError(f"Multiple Physics II {component} entries")
            courses[component] = course
        else:
            other_courses.append(course)
    course_statuses = {component: COURSE_STATUS[courses[component]["status"]]
                       if component in courses else "UNKNOWN" for component in COURSE_CODES}

    context = case["evaluation_context"]
    evaluation_date = context["evaluation_cutoff_date"]
    evidence_date = context["evidence_cutoff_date"]
    provenance = source_provenance(receipts, clauses, scope, subject)
    observation_date = max(row["latest_observation_day"] for row in provenance)
    term_field = pathway["term_field"]
    unmodeled = {
        **{key: value for key, value in student.items() if key not in ("degree", "coursework")},
        **{key: value for key, value in events.items() if key not in ("modality", term_field)},
        "exact_degree_metadata": degree,
    }
    if student["coursework"]:
        unmodeled["other_coursework"] = other_courses
        unmodeled["physics_ii_code_grade_and_term"] = {
            component: {key: value for key, value in course.items() if key != "status"}
            for component, course in courses.items()
        }
    payload = {
        "case_id": case["case_id"],
        "scope": scope,
        "subject": subject,
        "modality": {"residential": "RESIDENTIAL"}[events["modality"]],
        "question": QUESTIONS[(scope, case["question_scope"])],
        "term_kind": pathway["term_kind"],
        "target_term": events[term_field],
        "question_as_of": "TARGET_TERM",
        "evaluation_date": evaluation_date,
        "observation_date": observation_date,
        "award": {
            "kind": {"AA": "AA"}[degree["degree_type"]],
            "status": award_status,
            "award_month": policy.parse_date(degree[date_field]).isoformat()[:7],
            "award_term": None,
        },
        "physics_ii_lecture": course_statuses["lecture"],
        "physics_ii_lab": course_statuses["lab"],
        "program_access": access,
        "unmodeled_facts": unmodeled,
        "source_snapshot_ids": sorted(row["pinned_source_id"] for row in provenance
                                      if row["same_hash_and_observation_day"]),
    }
    errors = []
    if evaluation_date != evidence_date:
        errors.append("FactRecord cannot carry different evaluation and evidence cutoffs")
    if observation_date > evidence_date:
        errors.append("Documented observation falls after the supplied evidence cutoff")
    try:
        fact = policy.FactRecord.from_json(payload)
    except ValueError as exc:
        fact = None
        errors.append(str(exc))

    return {
        "case_id": case["case_id"],
        "evidence_cutoff_date": evidence_date,
        "typed_payload": payload,
        "observation_provenance": provenance,
        "adapter_errors": errors,
    }, None if errors else fact


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evaluate", action="store_true", help="Emit raw predictions for valid facts")
    args = parser.parse_args()
    # The artifact commit changes HEAD, so compare the pinned inputs directly.
    for path in ("typed_policy.py", str(policy.REGISTRY_PATH.relative_to(ROOT))):
        pinned = subprocess.check_output(["git", "show", f"{EVALUATOR_COMMIT}:{path}"], cwd=ROOT)
        if (ROOT / path).read_bytes() != pinned:
            raise SystemExit(f"Pinned input differs: {path}")
    packet_bytes = FACTS.read_bytes()
    if hashlib.sha256(packet_bytes).hexdigest() != FACTS_SHA256:
        raise SystemExit("Fact packet digest mismatch")
    packet = json.loads(packet_bytes)
    registry = policy.default_registry()
    rows = []
    for case in packet["cases"]:
        row, fact = adapt(case, packet["source_receipts"], registry.clauses)
        if args.evaluate:
            row["raw_output"] = policy.evaluate(fact, registry).to_json() if fact is not None else None
        rows.append(row)
    print(json.dumps({
        "evaluator_commit": EVALUATOR_COMMIT,
        "facts_sha256": FACTS_SHA256,
        "adapter_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "interpretation": INTERPRETATION,
        "cases": rows,
    }, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
