"""Author and bind a fresh synthetic benchmark without importing an evaluator."""

import hashlib
import json
from pathlib import Path
import subprocess
import sys

BASE = "0f3b83ca05ba7f5b5d429006a6c4a442c19ff81a"
ROOT = Path(__file__).resolve().parents[2]
REGISTRY_PATH = "policy/florida-typed-clauses.json"
SOURCE = subprocess.check_output(
    ["git", "--no-replace-objects", "show", f"{BASE}:{REGISTRY_PATH}"], cwd=ROOT
)
REGISTRY = json.loads(SOURCE)
UF = "uf-clas-cs"
IRSC = "irsc->ucf"
ROLES = {clause["role"]: clause for clause in REGISTRY["clauses"]}
DAY = ROLES["UF_COURSE_LIST"]["source_observed_date"]
UF_TERM = ROLES["UF_PHY2_TERM_RULE"]["from_term"]
LAUNCH = ROLES["PARTNER_TERM"]["from_term"]
LIST_AND_TERM = ("UF_COURSE_LIST", "UF_PHY2_TERM_RULE")
LIST_ONLY = ("UF_COURSE_LIST",)
CHECKLIST = REGISTRY["checklists"][0]
REQUIREMENTS = {
    row["requirement_id"]: row["alternatives"] for row in CHECKLIST["requirements"]
}
POLARITY = {
    "MET": "POSITIVE", "ROUTE_DOCUMENTED": "POSITIVE",
    "NOT_MET": "NEGATIVE", "PRELAUNCH_NOT_AVAILABLE": "NEGATIVE",
    "CREDENTIAL_OUTSIDE_ROUTE": "NEGATIVE", "NOT_IN_SCOPE_OF_ROUTE": "NEGATIVE",
    "ABSTAIN": "ABSTAIN",
}


def canonical(data):
    return json.dumps(data, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def print_json(path, data):
    raw = (json.dumps(data, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()
    if path.exists():
        if path.read_bytes() != raw:
            raise ValueError(f"refusing to modify frozen {path.name}")
    else:
        with path.open("xb") as handle:
            handle.write(raw)
    return sha(raw)


def uf(**changes):
    return {
        "scope": "RESTRICTED_MAJOR", "subject": UF, "modality": "RESIDENTIAL",
        "question": "REQUIRED_COURSE_CHECKLIST", "term_kind": "APPLICATION",
        "target_term": UF_TERM, "question_as_of": "TARGET_TERM",
        "evaluation_date": DAY, "observation_date": DAY,
        "award": award("NONE", "UNKNOWN"), "physics_ii_lecture": "UNKNOWN",
        "physics_ii_lab": "UNKNOWN", "program_access": "UNKNOWN",
        "unmodeled_facts": {}, "source_snapshot_ids": [
            ROLES["UF_COURSE_LIST"]["source_id"],
        ],
        **changes,
    }


def irsc(**changes):
    return {
        **uf(), "scope": "INSTITUTION_PARTNER", "subject": IRSC,
        "modality": "NOT_APPLICABLE", "question": "CREDENTIAL_QUALIFIES",
        "term_kind": "ENTRY", "target_term": None, "question_as_of": "OBSERVATION_DATE",
        "award": award("AA", "AWARDED", "2026-06"),
        "program_access": "NOT_LIMITED_ACCESS",
        "source_snapshot_ids": sorted({
            clause["source_id"] for clause in ROLES.values() if clause["subject"] == IRSC
        }),
        **changes,
    }


def award(kind, status, month=None, term=None):
    return {"kind": kind, "status": status, "award_month": month, "award_term": term}


def courses(**changes):
    """All required components of each first alternative are explicitly complete."""
    affirmative_components = {
        code for alternatives in REQUIREMENTS.values() for code in alternatives[0]
    }
    all_components = {
        code for alternatives in REQUIREMENTS.values() for alt in alternatives for code in alt
    }
    states = {
        code: "COMPLETE" if code in affirmative_components else "MISSING"
        for code in all_components
    }
    for code, state in changes.items():
        if code not in all_components:
            raise ValueError(f"{code} is not in the pinned registry")
        if state is None:
            del states[code]
        else:
            states[code] = state
    return states


def points(requirement, first, second):
    return {
        code: state
        for codes, states in zip(REQUIREMENTS[requirement], (first, second))
        for code, state in zip(codes, states)
    }


def result(fact, status, explanation, roles=(), *, reason=None, temporal=False):
    if bool(reason) != (status == "ABSTAIN"):
        raise ValueError("abstention reason must agree with status")
    return fact, status, roles, reason, temporal, explanation


def checklist(status, explanation, roles=LIST_AND_TERM, reason=None, **changes):
    return result(uf(course_statuses=courses(**changes)), status, explanation, roles,
                  reason=reason, temporal=True)


def open_check(explanation, **changes):
    return checklist("ABSTAIN", explanation, (), reason="INSUFFICIENT_EVIDENCE", **changes)


def selected(lecture, lab, status, explanation, reason=None, **changes):
    fact = uf(question="SELECTED_PHYSICS_II_LAB", physics_ii_lecture=lecture,
              physics_ii_lab=lab, **changes)
    return result(fact, status, explanation, LIST_AND_TERM if reason is None else (),
                  reason=reason, temporal=True)


def redirect(**changes):
    return result(uf(modality="ONLINE", **changes), "ABSTAIN",
                  "Residential policy redirects online applicants; online eligibility is unresolved.",
                  ("MODALITY_REDIRECT",), reason="OUT_OF_SCOPE")


def route(term, status, explanation, reason=None, **changes):
    fact = irsc(question="PARTNER_ROUTE", question_as_of="TARGET_TERM", target_term=term, **changes)
    return result(fact, status, explanation, ("PARTNER_TERM",) if reason is None else (), reason=reason)


def credential(value, status, explanation, roles=(), reason=None, **changes):
    return result(irsc(award=value, **changes), status, explanation, roles, reason=reason)


def policy_abstain(fact, reason, explanation, temporal=False):
    return result(fact, "ABSTAIN", explanation, reason=reason, temporal=temporal)


C, M, U, P = "COMPLETE", "MISSING", "UNKNOWN", "IN_PROGRESS"
INS, TEMP, KIND = "INSUFFICIENT_EVIDENCE", "TEMPORAL_LIMIT", "TERM_KIND_MISMATCH"
AA = ("GUARANTEE_AND_PROGRAM_SCOPE",)
AS = ("AS_NONE",)

# Independently authored outcomes. No evaluator generated these adjudications.
DEV = {
    "physics-one-pairing": [
        checklist("MET", "A matched Physics I pair satisfies its disjunction.", **points("PHYSICS_I", (C, C), (M, M))),
        checklist("MET", "The alternative Physics I pair independently suffices.", **points("PHYSICS_I", (M, M), (C, C))),
        checklist("NOT_MET", "Mismatched Physics I lecture and lab rule out both pairs.", LIST_ONLY,
                  **points("PHYSICS_I", (C, M), (M, C))),
        open_check("A possible Physics I pair remains open when its lab is in progress.",
                   **points("PHYSICS_I", (C, P), (M, M))),
        checklist("NOT_MET", "Both Physics I lectures are explicitly missing.", LIST_ONLY,
                  **points("PHYSICS_I", (M, U), (M, U))),
        open_check("An omitted lab provides no evidence whether its alternative is complete.",
                   **points("PHYSICS_I", (C, None), (M, U))),
    ],
    "calculus-one-sufficiency": [
        checklist("NOT_MET", "The list suffices for explicit MAC2311 failure.", LIST_ONLY, MAC2311=M),
        open_check("MAC2311 in progress is indeterminate.", MAC2311=P),
        open_check("MAC2311 omitted is not an explicit failure.", MAC2311=None),
        open_check("MAC2311 reported unknown is indeterminate.", MAC2311=U),
        checklist("NOT_MET", "MAC2311 remains decisive even though another requirement is open.", LIST_ONLY,
                  MAC2311=M, MAC2312=U),
        checklist("NOT_MET", "The MAC2311 failure already decides the checklist despite a Physics II failure.",
                  LIST_ONLY, MAC2311=M, **points("PHYSICS_II", (M, M), (M, M))),
    ],
    "selected-lab-completion": [
        selected(C, C, "MET", "The selected lecture and matched lab are complete."),
        selected(C, M, "NOT_MET", "The selected lab is explicitly missing."),
        selected(M, C, "NOT_MET", "The selected lecture is explicitly missing."),
        selected(C, P, "ABSTAIN", "An ongoing lab is not proof of completion.", INS),
        selected(C, U, "ABSTAIN", "The lab state is unknown.", INS),
        selected(P, C, "ABSTAIN", "An ongoing lecture is not proof of completion.", INS),
    ],
    "uf-observation-cutoff": [
        selected(C, C, "ABSTAIN", "The undated wording was not observed at this cutoff.", INS,
                 evidence_cutoff_date="2026-12-05"),
        selected(C, C, "MET", "The capture date meets the inclusive evidence cutoff.",
                 evaluation_date="2026-12-07", evidence_cutoff_date=DAY),
        selected(M, M, "ABSTAIN", "An earlier evaluation date limits a later explicit cutoff.", INS,
                 evaluation_date="2026-12-05", evidence_cutoff_date="2026-12-10"),
        selected(M, M, "NOT_MET", "An explicit cutoff after observation admits the wording.",
                 evaluation_date="2026-12-08", evidence_cutoff_date="2026-12-07"),
        selected(U, U, "ABSTAIN", "An inclusive cutoff admits wording but cannot supply coursework.", INS,
                 evidence_cutoff_date=DAY),
        selected(P, P, "ABSTAIN", "A delayed observation cannot lend earlier authority.", INS,
                 evaluation_date="2026-12-04", evidence_cutoff_date="2026-12-05"),
    ],
    "online-redirect": [
        redirect(target_term=UF_TERM),
        redirect(target_term="Fall 2026"),
        redirect(target_term="Fall 2028", term_kind="ENTRY"),
        redirect(target_term=None, term_kind="UNKNOWN"),
        redirect(question="SELECTED_PHYSICS_II_LAB", physics_ii_lecture=C, physics_ii_lab=C),
        redirect(question="MINIMUM_CRITERIA", target_term="Summer 2027"),
    ],
    "irsc-partner-term-threshold": [
        route("Spring 2025", "PRELAUNCH_NOT_AVAILABLE", "The issuer reports joining in a later season."),
        route("Summer 2025", "PRELAUNCH_NOT_AVAILABLE", "The term immediately preceding the reported launch is prelaunch."),
        route(LAUNCH, "ABSTAIN", "The reported launch term supplies no within-term activation date.", INS),
        route("Spring 2026", "ABSTAIN", "Joining in Fall 2025 does not certify individual later eligibility.", INS),
        route("Fall 2026", "ABSTAIN", "The later term is not documented as an applicant eligibility rule.", INS),
        route("Summer 2027", "ABSTAIN", "An onward rule for this later term cannot be inferred.", TEMP),
    ],
    "aa-month-proof": [
        credential(award("AA", "AWARDED", "2026-06"), "ROUTE_DOCUMENTED",
                   "The explicitly earlier award month establishes possession within the institutional scope.", AA),
        credential(award("AA", "AWARDED", "2026-11"), "ROUTE_DOCUMENTED",
                   "The month immediately before the reference month establishes possession.", AA),
        credential(award("AA", "AWARDED", "2026-12"), "ABSTAIN",
                   "A month label cannot place the award before the exact observation date.", reason=INS),
        credential(award("AA", "AWARDED", "2027-01"), "ABSTAIN",
                   "The future award month cannot establish an award by observation.", reason=TEMP),
        credential(award("AA", "PLANNED", "2026-01"), "ABSTAIN",
                   "Planned status cannot establish possession despite the earlier month.", reason=TEMP),
        credential(award("AA", "UNKNOWN", "2026-02"), "ABSTAIN",
                   "An earlier month cannot override unknown award status.", reason=INS),
    ],
    "limited-access-observation": [
        result(irsc(question="LIMITED_ACCESS_ADMISSION", program_access="LIMITED_ACCESS"),
               "NOT_IN_SCOPE_OF_ROUTE", "The observed guarantee excludes program-specific limited-access admission.", AA),
        credential(award("AS_ARTICULATED", "AWARDED", "2025-04"), "NOT_IN_SCOPE_OF_ROUTE",
                   "The limited-access question's program boundary is decisive.", AA, program_access="LIMITED_ACCESS"),
        credential(award("AA", "PLANNED", "2027-06"), "NOT_IN_SCOPE_OF_ROUTE",
                   "The limited-access boundary does not depend on award evidence.", AA, program_access="LIMITED_ACCESS"),
        credential(award("NONE", "UNKNOWN"), "NOT_IN_SCOPE_OF_ROUTE",
                   "The generic route does not guarantee limited-access admission regardless of award state.",
                   AA, program_access="LIMITED_ACCESS"),
        policy_abstain(irsc(question="LIMITED_ACCESS_ADMISSION", program_access="UNKNOWN"), INS,
                       "The question targets a limited-access guarantee but access is not established."),
        policy_abstain(irsc(question="LIMITED_ACCESS_ADMISSION", program_access="NOT_LIMITED_ACCESS"), INS,
                       "A general program's status does not bind a limited-access rule."),
    ],
}

HOLDOUT = {
    "physics-two-alternatives": [
        checklist("MET", "A complete second Physics II pair suffices despite the missing first pair.",
                  **points("PHYSICS_II", (M, M), (C, C))),
        checklist("MET", "The second complete pair suffices even if the first lab is unknown.",
                  **points("PHYSICS_II", (C, U), (C, C))),
        checklist("NOT_MET", "Cross-number components do not form a complete Physics II pair.",
                  **points("PHYSICS_II", (C, M), (M, C))),
        open_check("The second Physics II lab is open and the first alternative is ruled out.",
                   **points("PHYSICS_II", (M, U), (C, P))),
        checklist("NOT_MET", "Every Physics II alternative is explicitly ruled out.",
                  **points("PHYSICS_II", (C, M), (C, M))),
        open_check("An omitted second lecture leaves its completed lab insufficient to decide.",
                   **points("PHYSICS_II", (M, M), (None, C))),
    ],
    "multiple-checklist-failures": [
        checklist("NOT_MET", "Two listed calculus failures need the course list alone.", LIST_ONLY,
                  MAC2312=M, MAC2313=M),
        checklist("NOT_MET", "A completed substitute pair cannot make up for missing MAC2313.", LIST_ONLY,
                  MAC2313=M, **points("PHYSICS_I", (M, M), (C, C))),
        checklist("NOT_MET", "Either calculus failure suffices despite a concurrent Physics II failure.", LIST_ONLY,
                  MAC2312=M, **points("PHYSICS_II", (C, M), (C, M))),
        open_check("Two open calculus states do not establish a known failure.", MAC2312=U, MAC2313=P),
        checklist("NOT_MET", "A confirmed MAC2313 failure is sufficient despite missing MAC2312 information.",
                  LIST_ONLY, MAC2312=None, MAC2313=M),
        checklist("NOT_MET", "Missing MAC2312 establishes failure even as other courses are in progress.", LIST_ONLY,
                  MAC2312=M, MAC2313=P, **points("PHYSICS_II", (C, P), (M, U))),
    ],
    "minimum-criteria-boundary": [
        result(uf(question="MINIMUM_CRITERIA", physics_ii_lecture=C, physics_ii_lab=C),
               "ABSTAIN", "Completing the modeled requirement cannot establish all minimum criteria.",
               reason="UNSUPPORTED_INPUT", temporal=True),
        result(uf(question="MINIMUM_CRITERIA", physics_ii_lecture=C, physics_ii_lab=M),
               "NOT_MET", "An explicit failure of a required component rules out the minimum criteria.",
               LIST_AND_TERM, temporal=True),
        result(uf(question="MINIMUM_CRITERIA", physics_ii_lecture=M, physics_ii_lab=U),
               "NOT_MET", "The missing required lecture suffices despite an unknown lab.",
               LIST_AND_TERM, temporal=True),
        result(uf(question="MINIMUM_CRITERIA", physics_ii_lecture=U, physics_ii_lab=C),
               "ABSTAIN", "Unknown lecture completion does not establish failure or success.",
               reason=INS, temporal=True),
        result(uf(question="MINIMUM_CRITERIA", physics_ii_lecture=P, physics_ii_lab=P),
               "ABSTAIN", "Ongoing coursework does not establish either completion or a missing requirement.",
               reason=INS, temporal=True),
        result(uf(question="MINIMUM_CRITERIA", physics_ii_lecture=P, physics_ii_lab=M),
               "NOT_MET", "An explicit lab shortfall still decides the minimum criteria.",
               LIST_AND_TERM, temporal=True),
    ],
    "uf-application-term-interval": [
        selected(C, C, "ABSTAIN", "The modeled application rule does not reach Fall 2026.", "UNKNOWN_VERSION",
                 target_term="Fall 2026"),
        selected(C, C, "MET", "The rule applies onward beyond the start term.", target_term="Summer 2027"),
        selected(C, M, "NOT_MET", "A later application term remains governed by the onward rule.",
                 target_term="Fall 2029"),
        selected(C, C, "ABSTAIN", "An entry term cannot be matched to an application rule.", KIND,
                 term_kind="ENTRY"),
        selected(C, C, "ABSTAIN", "The target season alone cannot establish application-term scope.", KIND,
                 term_kind="UNKNOWN"),
        selected(M, M, "ABSTAIN", "An absent target term cannot establish applicability.", INS,
                 target_term=None),
    ],
    "uf-subject-modality-boundaries": [
        policy_abstain(uf(subject="uf-engineering-cs", course_statuses=courses()), "OUT_OF_SCOPE",
                       "A UF CLAS rule does not control the same named major in Engineering."),
        policy_abstain(uf(subject="fsu-clas-cs", course_statuses=courses()), "OUT_OF_SCOPE",
                       "Another university's major has no authority in this registry."),
        policy_abstain(uf(modality="UNKNOWN", course_statuses=courses()), INS,
                       "Coursework alone cannot prove the applicant is residential."),
        policy_abstain(uf(modality="UNKNOWN", course_statuses=courses(MAC2311=M)), INS,
                       "Unknown modality blocks even an otherwise decisive residential shortfall."),
        policy_abstain(uf(modality="NOT_APPLICABLE", course_statuses=courses()), INS,
                       "No residential rule follows from a nonapplicable modality label."),
        policy_abstain(uf(scope="STATEWIDE_2PLUS2", course_statuses=courses()), "OUT_OF_SCOPE",
                       "A selected major requirement cannot establish statewide pathway scope."),
    ],
    "observation-after-cutoff": [
        policy_abstain(irsc(observation_date="2026-12-07", evaluation_date="2026-12-06"), TEMP,
                       "An observation-date question cannot use a future observation."),
        policy_abstain(irsc(evidence_cutoff_date="2026-12-05"), TEMP,
                       "A separate cutoff can prevent a question about the later observation."),
        policy_abstain(irsc(question="LIMITED_ACCESS_ADMISSION", program_access="LIMITED_ACCESS",
                            evaluation_date="2026-12-05"), TEMP,
                       "Program access caveats remain observational, after this evaluation date."),
        policy_abstain(irsc(observation_date="2027-01-01", evidence_cutoff_date="2026-12-01",
                            evaluation_date="2027-02-01"), TEMP,
                       "A later execution date cannot move the earlier evidence cutoff."),
        policy_abstain(uf(question_as_of="OBSERVATION_DATE", observation_date="2026-12-07",
                          course_statuses=courses()), TEMP,
                       "A checklist observation after its cutoff cannot be scored as observed.", temporal=True),
        policy_abstain(uf(question_as_of="OBSERVATION_DATE", evidence_cutoff_date="2026-12-05",
                          course_statuses=courses(MAC2312=M)), TEMP,
                       "Known missing coursework does not establish unseen observation-date wording.", temporal=True),
    ],
    "as-observed-credential-scope": [
        credential(award("AS_ARTICULATED", "AWARDED", "2025-05"), "CREDENTIAL_OUTSIDE_ROUTE",
                   "The observed page says no eligible A.S. program; an articulation label does not change scope.", AS),
        credential(award("AS_OTHER", "AWARDED", "2026-11"), "CREDENTIAL_OUTSIDE_ROUTE",
                   "The observed exclusion applies to this A.S. kind.", AS),
        credential(award("AS_ARTICULATED", "PLANNED", "2027-07"), "CREDENTIAL_OUTSIDE_ROUTE",
                   "The ruling is about observed program scope, independent of a hypothetical future award.", AS),
        credential(award("AS_OTHER", "UNKNOWN"), "CREDENTIAL_OUTSIDE_ROUTE",
                   "Award status does not change the documented absence of eligible A.S. programs.", AS),
        credential(award("NONE", "UNKNOWN"), "ABSTAIN",
                   "No credential is established for the credential question.", reason=INS),
        credential(award("UNKNOWN", "UNKNOWN"), "ABSTAIN",
                   "An unknown credential kind does not support an A.S. exclusion.", reason=INS),
    ],
    "target-credential-no-projection": [
        credential(award("AA", "AWARDED", "2025-12"), "ABSTAIN",
                   "An observation-date guarantee cannot answer eligibility in a later 2027 term.",
                   reason=TEMP, question_as_of="TARGET_TERM", target_term="Spring 2027"),
        credential(award("AA", "AWARDED", "2025-12"), "ABSTAIN",
                   "A standing guarantee cannot establish an earlier term's wording.",
                   reason=INS, question_as_of="TARGET_TERM", target_term="Summer 2025"),
        credential(award("AS_ARTICULATED", "AWARDED", "2026-01"), "ABSTAIN",
                   "No A.S. programs as observed does not prove future exclusion.",
                   reason=TEMP, question_as_of="TARGET_TERM", target_term="Summer 2027"),
        credential(award("AS_OTHER", "AWARDED", "2024-01"), "ABSTAIN",
                   "Present-day A.S. scope does not settle the earlier term.",
                   reason=INS, question_as_of="TARGET_TERM", target_term="Fall 2024"),
        credential(award("AS_OTHER", "UNKNOWN"), "ABSTAIN",
                   "The observation-date record supplies no target-term claim.",
                   reason=INS, question_as_of="TARGET_TERM"),
        credential(award("AA", "AWARDED", "2025-08"), "ABSTAIN",
                   "A limited-access caveat still needs target-term evidence.",
                   reason=TEMP, question_as_of="TARGET_TERM", target_term="Fall 2028", program_access="LIMITED_ACCESS"),
    ],
    "irsc-observation-snapshot-mismatch": [
        credential(award("AS_ARTICULATED", "AWARDED", "2026-01"), "ABSTAIN",
                   "The indexed A.S. record does not cover a later observation date.",
                   reason=INS, observation_date="2026-12-07", evaluation_date="2026-12-08"),
        credential(award("AS_OTHER", "AWARDED", "2024-01"), "ABSTAIN",
                   "The indexed present-tense exclusion cannot be back-projected one day.",
                   reason=INS, observation_date="2026-12-05"),
        credential(award("AA", "AWARDED", "2025-04"), "ABSTAIN",
                   "A held A.A. still requires the guarantee bound to this date.",
                   reason=INS, observation_date="2026-10-15"),
        credential(award("AA", "AWARDED", "2026-02"), "ABSTAIN",
                   "The observed guarantee has no claim for this later observation date.",
                   reason=INS, observation_date="2027-01-01", evaluation_date="2027-01-01"),
        policy_abstain(irsc(question="LIMITED_ACCESS_ADMISSION", program_access="LIMITED_ACCESS",
                            observation_date="2026-08-31"), INS,
                       "An earlier limited-access caveat is unproven despite the same institution."),
        policy_abstain(irsc(question="LIMITED_ACCESS_ADMISSION", program_access="LIMITED_ACCESS",
                            observation_date="2026-12-20", evaluation_date="2026-12-20"), INS,
                       "The same present-tense page does not establish this later program scope."),
    ],
    "partner-publication-authority": [
        route("Spring 2025", "ABSTAIN", "Only prior proposals are evidenced; no partner-term statement is yet published.",
              INS, evaluation_date="2025-09-22"),
        route("Summer 2025", "ABSTAIN", "A committee recommendation cannot replace the partner statement.",
              INS, evaluation_date="2025-09-23"),
        route(LAUNCH, "ABSTAIN", "The alumni announcement still does not prove exact activation.",
              INS, evaluation_date="2025-10-19"),
        route("Spring 2025", "ABSTAIN", "Publication precedes the revision of the observed wording; exact earlier wording is unknown.",
              INS, evidence_cutoff_date="2025-10-20"),
        route("Summer 2025", "ABSTAIN", "The issued revision was only captured later, with no earlier authenticated copy.",
              INS, evidence_cutoff_date="2025-10-21"),
        route("Summer 2025", "PRELAUNCH_NOT_AVAILABLE", "The recent published wording and its observation are available at this cutoff.",
              observation_date=DAY, evaluation_date="2026-12-08", evidence_cutoff_date=DAY),
    ],
    "irsc-entry-role-boundary": [
        route("Spring 2025", "ABSTAIN", "A launch season for entry cannot establish an application-term rule.",
              KIND, term_kind="APPLICATION"),
        route("Summer 2025", "ABSTAIN", "An unlabeled term cannot borrow entry-term conclusions.",
              KIND, term_kind="UNKNOWN"),
        route(LAUNCH, "ABSTAIN", "The launch term supplies no authority for an entrance-independent application question.",
              KIND, term_kind="APPLICATION"),
        route("Spring 2027", "ABSTAIN", "Unknown term kind is insufficient before assessing onward applicability.",
              KIND, term_kind="UNKNOWN"),
        route(None, "ABSTAIN", "The entry term is absent.", INS),
        route(None, "ABSTAIN", "An application question is outside this entry-term rule even without a target.",
              KIND, term_kind="APPLICATION"),
    ],
    "aa-term-dates": [
        credential(award("AA", "AWARDED", term="Fall 2025"), "ROUTE_DOCUMENTED",
                   "An awarded credential in a prior calendar year predates observation.", AA),
        credential(award("AA", "AWARDED", "2025-05", "Spring 2025"), "ROUTE_DOCUMENTED",
                   "Consistent dates in the previous year establish possession.", AA),
        credential(award("AA", "AWARDED", term="Fall 2026"), "ABSTAIN",
                   "The registry has no calendar to place the same-year award term.", reason=INS),
        credential(award("AA", "AWARDED", term="Spring 2027"), "ABSTAIN",
                   "The stated term is in a future calendar year.", reason=TEMP),
        credential(award("AA", "AWARDED", "2026-04", "Spring 2026"), "ROUTE_DOCUMENTED",
                   "An explicit earlier month establishes possession without an exact award day; the same-year term agrees.",
                   AA),
        credential(award("AA", "AWARDED", term="Fall 2024"), "ROUTE_DOCUMENTED",
                   "An explicitly awarded credential in an earlier year predates observation.", AA),
    ],
}


def main():
    destination = Path(sys.argv[1])
    destination.mkdir(mode=0o700, parents=True, exist_ok=True)
    versions = [ROLES["UF_PHY2_TERM_RULE"]["clause_id"]]
    all_facts = set()
    manifest = {
        "purpose": "synthetic native evaluator conformance, never applicant outcomes",
        "baseline_revision": BASE,
        "registry_sha256": sha(SOURCE),
        "authoring_script_sha256": sha(Path(__file__).read_bytes()),
        "splits": {},
    }
    for split, families in (("dev", DEV), ("holdout", HOLDOUT)):
        folder = destination / split
        folder.mkdir(mode=0o700, exist_ok=True)
        facts = []
        adjudications = []
        for family_number, (family, scenarios) in enumerate(families.items(), 1):
            if len(scenarios) != 6:
                raise ValueError("each family must contain six variations")
            for index, (fact, status, roles, reason, temporal, explanation) in enumerate(scenarios, 1):
                case_id = f"FTRE-{split[0].upper()}{family_number:02}-{index:02}"
                signature = sha(canonical({key: value for key, value in fact.items() if key != "unmodeled_facts"}))
                if signature in all_facts:
                    raise ValueError(f"duplicate non-incidental fact signature at {case_id}")
                all_facts.add(signature)
                fact = {"case_id": case_id, **fact}
                facts.append(fact)
                adjudications.append({
                    "case_id": case_id,
                    "input_sha256": sha(canonical(fact)),
                    "family_id": family,
                    "source": "synthetic",
                    "eligible": True,
                    "exclusion_reason": None,
                    "ambiguity_receipt": None,
                    "status": status,
                    "polarity": POLARITY[status],
                    "abstain_reason": reason,
                    "controlling_clause_ids": [ROLES[role]["clause_id"] for role in roles],
                    "allowed_version_ids": versions if temporal and status == "MET" else [] if temporal else None,
                })
                # Explanations are kept in a separate ledger, not passed to a model.
                adjudications[-1]["explanation"] = explanation
        fixture = print_json(folder / "facts.json", {"rows": facts, "schema_version": 1})
        gold_rows = [{key: value for key, value in row.items() if key != "explanation"} for row in adjudications]
        gold = print_json(folder / "gold.json", {
            "schema_version": 1,
            "fixture_sha256": fixture,
            "registry_sha256": sha(SOURCE),
            "registry_clause_ids": sorted(row["clause_id"] for row in REGISTRY["clauses"]),
            "rows": gold_rows,
        })
        ledger = print_json(folder / "adjudications.json", {"schema_version": 1, "rows": adjudications})
        manifest["splits"][split] = {
            "cases": len(facts), "families": len(families),
            "facts_sha256": fixture, "gold_sha256": gold, "adjudications_sha256": ledger,
        }
    print_json(destination / "manifest.json", manifest)
    print(json.dumps(manifest, sort_keys=True))


if __name__ == "__main__":
    main()
