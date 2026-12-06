"""Term and scope qualified Florida policy checks; no personal data or admission prediction."""
from datetime import date
import hashlib
import json
from pathlib import Path

from typed_policy import CourseStatus, course_completion

SOURCES = json.loads((Path(__file__).parent / "policy/florida-versions.json").read_text())
CLAS_TERM_SOURCES = {"fall-2026": "uf-clas-cs-transition", "spring-2027": "uf-clas-cs-required"}
CLAS_TERMS = (*CLAS_TERM_SOURCES, "unknown")
ROUTE_TERMS = ("spring-2025", "fall-2025", "dec-2026", "unknown")
ROUTE_GUARANTEE = "ucf-guarantee"
ROUTE_SNAPSHOTS = {"irsc": ("irsc-current", ROUTE_GUARANTEE), "valencia": ("valencia-current", ROUTE_GUARANTEE)}
IRSC_ROLLOUT = ("ucf-board-2025", "irsc-launch")


def directconnect_scope(term, origin):
    """Select the legacy route's role-qualified evidence for a supported origin and period."""
    if origin not in ("irsc", "valencia"):
        return "unsupported", ()
    if term == "dec-2026":
        return "snapshot", ROUTE_SNAPSHOTS[origin]
    if origin == "irsc":
        if term == "spring-2025":
            return "pre-partner", IRSC_ROLLOUT[:1]
        if term == "fall-2025":
            return "rollout-context", IRSC_ROLLOUT
    return "unknown", ()



def result(status, reason, *sources):
    return {"status": status, "reason": reason, "sources": list(sources)}


EQUIVALENCE = {
    "unknown": ("Equivalence unknown", "No local course-equivalency evidence for Physics II and lab; a major-prerequisite check is not a transfer-credit decision."),
    "synthetic-established": ("Synthetic equivalence fixture: established", "Synthetic input only, not real evidence. Credit equivalence still does not decide the selected major prerequisite."),
    "synthetic-none": ("Synthetic equivalence fixture: none", "Synthetic input only, not real evidence. No equivalence is assumed; the selected major check is evaluated separately."),
}
CUTOFF = "2026-12-03"
STAGES = {"proposal": "Proposal only · not operative", "board-approval": "Approved · opening not established",
          "opening": "Operative on supplied opening date"}
LIMITS = (
    "Public pages were observed on 2026-12-03; their own effective dates, archives and later edits are not verified.",
    "Term labels map only to the two cited UF CLAS statements; no other term or version is inferred.",
    "Selected Physics II + lab prerequisite only: not GPA, attempts, course equivalency, deadlines, final review or admission.",
    "Transition review is a referral, not a decision; whether an applicant is eligible for flexibility is unknown here.",
    "Not a guarantee: no statewide A.A. route, college or department result promises UF CLAS CS admission or a term.",
)
NOT_RUN = result("Not evaluated", "Not part of this lane.")


def event_status(stage, observed_on):
    """Classify a synthetic policy event by stage; evidence after the cutoff is never verified."""
    try:
        observed = date.fromisoformat(observed_on)
    except (TypeError, ValueError):
        return "Unknown stage"
    if stage not in STAGES or observed.isoformat() != observed_on:
        return "Unknown stage"
    if observed > date.fromisoformat(CUTOFF):
        return "Post-cutoff evidence · not verified"
    return STAGES[stage]


_CLAS_RESULTS = {
    True: ("Selected check met", "Physics II with lab is documented; other program requirements are not decided here."),
    None: ("Insufficient evidence", "Physics II and lab completion is not established."),
    False: ("Selected check not met", "Physics II with lab is not complete and no documented exception applies to these inputs."),
}
_CLAS_TRANSITION = {
    True: ("Transition review", "UF CLAS describes possible Fall-only flexibility on Physics II with lab when the other prerequisites are complete. Refer for review."),
    None: ("Insufficient evidence", "Other prerequisites are not confirmed; cannot establish whether Fall-only flexibility can apply."),
    False: _CLAS_RESULTS[False],
}


def _legacy_completion(reported):
    # Legacy fields assert completion of the whole course group, including any required lab.
    status = (CourseStatus.COMPLETE if reported == "complete" else
              CourseStatus.UNKNOWN if reported == "unknown" else CourseStatus.MISSING)
    return course_completion((status,))


def _legacy_clas_screen(case, version):
    source = CLAS_TERM_SOURCES.get(version)
    if source is None:
        return result("Unknown policy version", "No verified local version matches the supplied target term.")
    complete = _legacy_completion(case["physics_ii"])
    if complete is False and version == "fall-2026":
        # This legacy label denotes the incoming cohort. A referral is not an application-term rule or a pass.
        return result(*_CLAS_TRANSITION[_legacy_completion(case["other_prereqs"])], source)
    return result(*_CLAS_RESULTS[complete], source)


def audit(case, latest=False):
    lane, term = case.get("lane"), case["term"]
    credit = eligibility = NOT_RUN
    if lane == "uf-clas-cs":
        version = "spring-2027" if latest else term
        route = result("Not evaluated", "This check only reviews a selected UF CLAS program prerequisite.")
        equivalence = case.get("equivalence", "unknown")
        if equivalence not in EQUIVALENCE:
            raise ValueError("equivalence must be unknown, synthetic-established or synthetic-none")
        credit = result(*EQUIVALENCE[equivalence], )
        eligibility = result("Eligibility unknown", "Whether this applicant qualifies for any UF review or flexibility is not established by the supplied facts.")
        screen = _legacy_clas_screen(case, version)
    elif lane == "directconnect":
        origin = case.get("origin")
        version = "dec-2026" if latest else term
        screen = result("Not evaluated", "DirectConnect is an institutional route, not admission to a specific program.")
        evidence_kind, evidence = directconnect_scope(version, origin)
        if evidence_kind == "unsupported":
            route = result("Unsupported policy scope", "No local DirectConnect rule matches this origin; another institution's rule cannot establish this route.")
        elif evidence_kind == "pre-partner":
            route = result("Not in documented partner scope", "The subsequent membership amendment identifies IRSC as a new partner. Other transfer routes are not evaluated.", *evidence)
        elif evidence_kind != "snapshot":
            route = result("Unknown policy version", "No verified operative membership and credential snapshot for this period; a board or announcement date is not an effective date.")
        elif origin == "irsc" and case["credential"] in {"as-articulated", "as-other"}:
            current, guarantee = evidence
            route = result("Credential outside documented route", "Current IRSC criteria say no IRSC A.S. programs qualify. The launch notice used broader wording.", current, IRSC_ROLLOUT[1], guarantee)
        else:
            credential = case["credential"]
            if credential in {"aa", "as-articulated"}:
                route = result("Institution route documented", "The supplied hypothetical awarded credential supports the named UCF route, subject to university policy. Neither term nor major is guaranteed.", *evidence)
            elif credential == "unknown":
                route = result("Insufficient evidence", "A qualifying awarded credential is not established.", *evidence)
            else:
                route = result("Credential outside documented route", "The documented route requires a qualifying awarded credential; other transfer routes are not evaluated.", *evidence)
    else:
        version = term
        route = result("Unsupported policy scope", "No local rule matches the supplied pathway or receiving program.")
        screen = result("Unsupported policy scope", "No local rule matches the supplied pathway or receiving program.")
    return {"route": route, "screen": screen,
            "credit": credit, "eligibility": eligibility,
            "admission": result("Not determined", "This auditor cannot confirm university or program admission."),
            "basis": version}


def clas(term, physics_ii, other_prereqs, equivalence="unknown"):
    return {"lane": "uf-clas-cs", "term": term, "physics_ii": physics_ii,
            "other_prereqs": other_prereqs, "equivalence": equivalence}


def ucf(term, origin, credential):
    return {"lane": "directconnect", "term": term, "origin": origin, "credential": credential}


def demo():
    records = json.loads((Path(__file__).parent / "policy/florida-regressions.json").read_text())
    counts = {method: {"exact": 0, "wrong_route_claims": 0, "version_leaks": 0} for method in ("qualified", "latest_only")}
    cases = {}
    for row in records:
        case = row["inputs"]
        cases[row["id"]] = {**row, "outputs": {}}
        for method, scores in counts.items():
            answer = audit(case, method == "latest_only")
            focus = answer["screen" if case["lane"] == "uf-clas-cs" else "route"]
            scores["exact"] += focus["status"] == row["expected_status"] and set(focus["sources"]) == set(row["expected_sources"])
            scores["wrong_route_claims"] += focus["status"] == "Institution route documented" and row["expected_status"] != focus["status"]
            scores["version_leaks"] += answer["basis"] != case["term"] and bool(focus["sources"])
            cases[row["id"]]["outputs"][method] = answer
    return {"cases": cases, "sources": SOURCES, "evaluation": counts,
            "scope": "Real published policy; hypothetical facts. Selected criteria only; no advising, certification or admission decision."}


# Explicit synthetic fixtures: real sources do not establish these stages or dates.
SYNTHETIC_EVENTS = (
    ("proposal", "Synthetic proposed prerequisite change", "proposal", "2026-06-01"),
    ("board-approval", "Synthetic board approval", "board-approval", "2026-09-01"),
    ("opening", "Synthetic opening date", "opening", "2026-11-01"),
    ("post-cutoff", "Synthetic announcement after the 2026-12-03 evidence cutoff", "opening", "2026-12-05"),
)


ROOT = Path(__file__).parent
PAIR_CASES = {"fall-2026": "p01", "spring-2027": "p02"}
TERM_BASES = {
    "fall-2026": ("Fall 2026 incoming-class transition", "Applies to the Fall 2026 incoming-class transition period."),
    "spring-2027": ("Spring 2027 application term", "Applies to the Spring 2027 application term onward."),
}
ADVISOR_QUESTION = ("Before relying on either result, ask a UF CLAS advisor: for my intended application term, "
                    "does the Physics II with lab requirement apply as written, or does a transition exception cover my record?")
DECISION_LIMITS = {
    "credit": "Course equivalency is a separate unknown. Neither term result transfers or denies credit.",
    "pathway": "A statewide A.A. or DirectConnect-style route is a different question and is not evaluated by this pair.",
    "admission": "Neither result predicts or confirms admission, a term offer or a transition-flexibility decision.",
}


def retrospective_evidence():
    """Checked December 6 provenance for the two scored cases, read from the committed reconciliation."""
    docs = ROOT / "docs"
    manifest = (docs / "florida-blind-review-input-2026-12-03.json").read_bytes()
    reconciliation_bytes = (docs / "florida-reconciliation-2026-12-06.json").read_bytes()
    reconciliation = json.loads(reconciliation_bytes)
    labels = json.loads((docs / "florida-verified-labels-2026-12-06.json").read_text())
    manifest_sha256 = hashlib.sha256(manifest).hexdigest()
    if not manifest_sha256 == reconciliation["manifest_sha256"] == labels["manifest_sha256"]:
        raise ValueError("Pair evidence does not match the frozen manifest hash")
    rows = {row["id"]: row for row in reconciliation["cases"]}
    capture = reconciliation["sources"]["uf-clas-cs"]
    cases = {}
    for term, case_id in PAIR_CASES.items():
        row, label = rows[case_id], labels["verified_cases"][case_id]
        if (row["scored"] is not True or row["evidence_gate"] != "verified_retrospective"
                or row["reconciled_label"] != label["expected_status"]
                or label["controlling_sources"] != [CLAS_TERM_SOURCES[term]]):
            raise ValueError(f"{case_id}: reconciliation row does not support the pair")
        cases[term] = {"case_id": case_id, "reconciled_label": row["reconciled_label"],
                       "controlling_sources": label["controlling_sources"],
                       "evidence_ref": f"docs/florida-reconciliation-2026-12-06.json#{case_id}",
                       "term_scope": row["blind_observation_vs_term"].split("; ", 1)[1]}
    return {
        "observed_on": "2026-12-06", "kind": "retrospective observation",
        "note": "A later observation of a page that states both term clauses. It shows what the page said on that day, not what a student saw at an earlier date.",
        "manifest_sha256": manifest_sha256, "reconciliation_sha256": hashlib.sha256(reconciliation_bytes).hexdigest(),
        "artifact_sha256": capture["local_capture"]["sha256"], "artifact_url": capture["local_capture"]["url"],
        "cases": cases,
    }


def pair(equivalence="unknown"):
    """Same fictitious facts under two UF CLAS CS terms; only the term changes."""
    facts = {"physics_ii": "missing", "other_prereqs": "complete"}
    terms = {term: audit(clas(term, equivalence=equivalence, **facts)) for term in ("fall-2026", "spring-2027")}
    ids = {i for answer in terms.values() for i in answer["screen"]["sources"]}
    return {
        "scope": "UF CLAS Computer Science only. Santa Fe College origin is hypothetical; facts are fictitious. Engineering CS is a separate lane.",
        "facts": facts, "terms": terms, "sources": {i: SOURCES[i] for i in sorted(ids)}, "limits": list(LIMITS),
        "structured_scope": {"institution": "University of Florida", "college": "College of Liberal Arts and Sciences",
                             "program": "Computer Science", "check": "Physics II with lab prerequisite only",
                             "origin": "Santa Fe College (hypothetical)", "facts_are": "fictitious"},
        "term_bases": {term: {"label": label, "scope": scope} for term, (label, scope) in TERM_BASES.items()},
        "retrospective_observation": retrospective_evidence(),
        "publication_date": {"status": "unknown",
                             "note": "No publication or last-updated date is recorded for the advising page. Observation dates are not publication or effective-from dates."},
        "advisor_question": ADVISOR_QUESTION, "decision_limits": dict(DECISION_LIMITS),
        "synthetic_policy_events": [{"id": key, "label": label, "stage": stage, "observed_on": observed,
                                     "synthetic": True, "status": event_status(stage, observed)}
                                    for key, label, stage, observed in SYNTHETIC_EVENTS],
    }
