"""Run the pinned typed evaluators on the fresh synthetic fact packet."""
import argparse
from collections import Counter
from datetime import datetime
from hashlib import sha256
import json
from pathlib import Path
import sys

NEW = "8cda7b8828daf7e600d5c3ab89e305b9c1facc18"
OLD = "36b0e93e78d33787f131158659f68b8f29bb7cbf"
FACT_SHA = "be7bf47696048fb6b33e2b07d9b9dcc4119504e5c585d1fde3aa8a9091b8ee12"
REGISTRY = Path("policy/florida-typed-clauses.json")
ENGINE_HASHES = {
    NEW: (
        "d02e5b6e98a04a5220847b6c78d6aa1f528eff0ad3b9911e84c83836ca6f63bf",
        "a1c6ba81d1cf1a1b765f85b8701388ba1f55cd1b06cc30c31698f612f76ccd93",
    ),
    OLD: (
        "5dead19589f5fc47cbf35c558c27bf4ad78b9574556908dc0334bda7c986ef0a",
        "da5d896f001a7715b1138b0d086db3883b917a415bf207cd27c8912624e1b421",
    ),
}
ROOT = Path(__file__).resolve().parents[1]
FACT = ROOT / "docs/florida-checklist-fresh-facts-2026-12-06.json"
COURSES = (
    "MAC2311", "MAC2312", "MAC2313", "PHY2053", "PHY2053L", "PHY2048",
    "PHY2048L", "PHY2054", "PHY2054L", "PHY2049", "PHY2049L",
)
STATUS = {
    "completed_prior_to_transfer": "COMPLETE",
    "not_completed_prior_to_transfer": "MISSING",
    "not_recorded_unknown": "UNKNOWN",
}
UF_SCOPE = "selected_published_pre_transfer_course_checklist_only"
IRSC_SCOPE = "named_partner_pathway_retrospective_threshold_only"


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def instant(value):
    return datetime.fromisoformat(value)


def source_inputs(case, sources):
    cutoff = instant(case["evaluation_as_of_utc"])
    known = case["evidence_known_by_cutoff"]
    later = case["post_cutoff_evidence_observed_later"]
    evidence = []
    for source_id in dict.fromkeys(known + later):
        source = sources[source_id]
        observed = instant(source["observed_utc"])
        published = source["publication_timestamp_utc"]
        modified = source["modified_timestamp_utc"]
        anchor = instant(published) if published else observed
        policy_known = anchor <= cutoff and (modified is None or instant(modified) <= cutoff)
        if policy_known != (source_id in known):
            raise ValueError(f"Packet cutoff classification differs for {source_id}")
        source_fields = (
            "source_id", "url", "sha256", "observed_utc", "publication_timestamp_utc",
            "modified_timestamp_utc", "exact_section", "reuse_status",
        )
        evidence.append({
            **{key: source[key] for key in source_fields},
            "policy_known_by_cutoff": policy_known,
            "capture_observed_by_cutoff": observed <= cutoff,
        })
    return evidence


def adapt(case, sources):
    evidence = source_inputs(case, sources)
    latest_observed = max(instant(source["observed_utc"]) for source in evidence)
    cutoff = instant(case["evaluation_as_of_utc"]).date().isoformat()
    scope = case["question_scope"]
    term = case["application_term"]
    if term.split()[0].lower() != case["term_type"]:
        raise ValueError("Term label and season differ")
    term_kind = {"application_term": "APPLICATION", "target_transfer_term": "ENTRY"}[case["term_role"]]
    award = {"kind": "UNKNOWN", "status": "UNKNOWN", "award_month": None, "award_term": None}
    coursework = {}
    if scope == UF_SCOPE:
        target = (case["receiving_institution"], case["receiving_college"], case["program"], case["modality"])
        if target != ("University of Florida", "College of Liberal Arts and Sciences (CLAS)",
                      "Computer Science", "residential"):
            raise ValueError(f"Unsupported checklist target: {target}")
        subject = ("RESTRICTED_MAJOR", "uf-clas-cs", "RESIDENTIAL", "REQUIRED_COURSE_CHECKLIST")
        coursework = dict.fromkeys(COURSES, "UNKNOWN")
        seen = set()
        for component in case.get("coursework_checklist_facts", {}).values():
            code = component["course"]
            if code in seen or code not in coursework:
                raise ValueError(f"Unexpected or duplicate course: {code}")
            seen.add(code)
            coursework[code] = STATUS[component.get("status", "not_recorded_unknown")]
    elif scope == IRSC_SCOPE:
        pathway = case.get("applicant_pathway_facts", {})
        target = (case["origin_institution"], case["receiving_institution"])
        if target != ("Indian River State College", "University of Central Florida"):
            raise ValueError(f"Unsupported partner route: {target}")
        if pathway.get("origin_institution", target[0]) != target[0]:
            raise ValueError("Pathway origin differs from case origin")
        subject = ("INSTITUTION_PARTNER", "irsc->ucf", "NOT_APPLICABLE", "PARTNER_ROUTE")
        award = {
            "kind": {None: "UNKNOWN", "Florida_AA_degree": "AA"}[pathway.get("awarded_credential")],
            "status": {None: "UNKNOWN", "completed_prior_to_transfer": "AWARDED"}[pathway.get("credential_status")],
            "award_month": pathway.get("award_month"),
            "award_term": pathway.get("award_term"),
        }
    else:
        raise ValueError(f"Unsupported selected question scope: {scope}")

    native = {
        "case_id": case["case_id"],
        **dict(zip(("scope", "subject", "modality", "question"), subject)),
        "term_kind": term_kind, "target_term": term, "question_as_of": "TARGET_TERM",
        "evaluation_date": cutoff, "evidence_cutoff_date": cutoff,
        "observation_date": latest_observed.date().isoformat(),
        "award": award, "physics_ii_lecture": "UNKNOWN", "physics_ii_lab": "UNKNOWN",
        "program_access": "UNKNOWN", "unmodeled_facts": {},
        "source_snapshot_ids": [source["source_id"] for source in evidence],
        "course_statuses": coursework,
    }
    return native, evidence


def scoped_registry(api, clause_catalog, evidence):
    # Source IDs and capture hashes differ between the fixture and pinned registry.
    # Select by publisher URL, keep native clauses and dates intact, and expose the binding.
    by_url = {source["url"]: source for source in evidence}
    clauses = [clause for clause in clause_catalog.clauses if clause.source_url in by_url]
    if {clause.source_url for clause in clauses} != by_url.keys():
        raise ValueError("A packet source is missing from the pinned registry")
    binding = []
    for clause in clauses:
        source = by_url[clause.source_url]
        if clause.source_observed_date != instant(source["observed_utc"]).date():
            raise ValueError(f"Registry observation date differs for {clause.clause_id}")
        for attr, field in (("publication_date", "publication_timestamp_utc"),
                            ("last_modified_date", "modified_timestamp_utc")):
            value = source[field]
            if getattr(clause, attr) != (instant(value).date() if value else None):
                raise ValueError(f"Registry {attr} differs for {clause.clause_id}")
        binding.append({
            "clause_id": clause.clause_id, "packet_source_id": source["source_id"],
            "registry_source_id": clause.source_id, "registry_source_sha256": clause.source_sha256,
            "registry_source_observed_date": clause.source_observed_date.isoformat(),
        })
    if hasattr(clause_catalog, "checklists"):
        return api.Registry(clauses, clause_catalog.checklists), binding
    return api.Registry(clauses), binding


def execute(api, catalog, case, native, evidence):
    registry, binding = scoped_registry(api, catalog, evidence)
    result = {
        "case_id": case["case_id"], "question_scope": case["question_scope"],
        "term_role": case["term_role"], "term_type": case["term_type"],
        "evaluation_as_of_utc": case["evaluation_as_of_utc"],
        "evidence_cutoff_utc": case["evaluation_as_of_utc"],
        "prompt_question": case["prompt_question"],
        "source_timing": evidence, "registry_binding": binding,
        "common_mapped_input": native,
    }
    if native["question"] not in api.Question.__members__:
        return {**result, "execution": "unsupported_input",
                "detail": "The native Question enum has no full required-course checklist question."}

    row = dict(native)
    if not hasattr(catalog, "checklists"):
        # The old schema can express this case's equal cutoff through evaluation_date.
        # It has no checklist field, which is empty for the partner-route question.
        if row["evaluation_date"] != row["evidence_cutoff_date"] or row["course_statuses"]:
            raise ValueError("The old input projection would lose a decision-critical fact")
        del row["evidence_cutoff_date"]
        del row["course_statuses"]
    result["native_input_attempted"] = row
    try:
        fact = api.FactRecord.from_json(row)
    except ValueError as error:
        return {**result, "execution": "native_constructor_rejection",
                "exception": {"type": type(error).__name__, "message": str(error)}}
    return {**result, "execution": "evaluated", "raw_output": api.evaluate(fact, registry).to_json()}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--engine-root", type=Path, required=True)
    parser.add_argument("--revision", choices=(NEW, OLD), required=True)
    args = parser.parse_args()
    if digest(FACT) != FACT_SHA:
        raise ValueError("Fact packet SHA-256 differs from the pinned bytes")
    packet = json.loads(FACT.read_bytes())
    sources = {source["source_id"]: source for source in packet["sources"]}
    mapped = [(case, *adapt(case, sources)) for case in packet["cases"]]
    if len(mapped) != 7 or len({case["case_id"] for case, _, _ in mapped}) != len(mapped):
        raise ValueError("Expected seven unique original case IDs")

    engine = args.engine_root.resolve()
    evaluator_hash = digest(engine / "typed_policy.py")
    registry_hash = digest(engine / REGISTRY)
    if (evaluator_hash, registry_hash) != ENGINE_HASHES[args.revision]:
        raise ValueError("Evaluator and registry bytes must match the selected pinned revision")
    sys.path.insert(0, str(engine))
    import typed_policy as api

    if Path(api.__file__).resolve() != engine / "typed_policy.py" or api.REGISTRY_PATH != engine / REGISTRY:
        raise ValueError("Evaluator and registry must load from the requested engine root")
    catalog = api.default_registry()
    outcomes = [execute(api, catalog, case, native, evidence) for case, native, evidence in mapped]
    report = {
        "packet_id": packet["packet_id"], "packet_created_utc": packet["created_utc"],
        "fact_sha256": FACT_SHA, "adapter_sha256": digest(Path(__file__)),
        "evaluator_revision": args.revision, "evaluator_sha256": evaluator_hash,
        "registry_sha256": registry_hash, "synthetic": True, "scored": False,
        "execution_counts": dict(Counter(row["execution"] for row in outcomes)),
        "cases": outcomes,
    }
    print(json.dumps(report, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
