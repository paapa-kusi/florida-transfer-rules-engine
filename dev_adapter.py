"""Evaluate a synthetic development facts packet against exact reviewed clause captures."""

import argparse
from collections import Counter
from dataclasses import dataclass, fields, replace
from datetime import date
from enum import Enum
from hashlib import sha256
import json
from pathlib import Path
from types import MappingProxyType

import typed_policy as tp


@dataclass(frozen=True)
class ClaimSpans:
    clause_sha256: str
    section: str
    # Zero-based half-open byte intervals and their digests in the registered response.
    spans: tuple[tuple[int, int, str], ...]

    checklist_sha256: str | None = None

    def __post_init__(self):
        object.__setattr__(self, "spans", tuple(tuple(span) for span in self.spans))

    def matches(self, clause, section, content):
        artifact = clause.pre_cutoff_artifact_sha256
        return clause.provenance_status == "FROZEN_PACKET" and self.section == section \
            and (artifact is None or tp._is_sha256(artifact)) and self.clause_sha256 == clause_fingerprint(clause) and bool(self.spans) and all(
            0 <= start < end <= len(content) and digest(content[start:end]) == expected
            for start, end, expected in self.spans
        )


IRSC_PAGE_SECTION = "DirectConnect to UCF program overview, footnote, and A.S. eligibility note"
# Independently pin the complete reviewed clause, including its scope, authority and dates.
# These spans were reviewed against the surviving exact bytes in the local reconciliation vault.
REVIEWED_CLAIMS = MappingProxyType({
    "IRSC-DC-LEGAL-GUARANTEE-AND-PROGRAM-SCOPE": ClaimSpans("5ab9728f5169353cc04a6ef45f9b2d7e3c2b4cdf0ba10ec95acb2836347dfb77", IRSC_PAGE_SECTION, (
        (301960, 302069, "da97160bbf282da7668eb93d9b773b9693136a80f125997b25b1e53c771d4fbf"),
        (311867, 312072, "b60a019492da5019eaa7d31f7f70cbef38ef373a1a324c27f41e07bed821d1b7"),
    )),
    "IRSC-DC-LEGAL-AS-NONE-CURRENTLY": ClaimSpans("7c5beff31eedf44d6c9528ea708f62b01c20d00e7559c9524ff0f90d42cb82fa", IRSC_PAGE_SECTION, (
        (312153, 312294, "c1abe35f7337ad58e1b379186c1f2ce6b5cb6bd2d15c1052b9620a9fb0e502e7"),
    )),
    "IRSC-DC-ALUMNI-HISTORICAL-AA": ClaimSpans("bc59197b0f86fd52120339867978cb0bc16daae5f5b13961d147651d693968ff", "Partnership announcement body", (
        (265983, 266175, "2218c6e6a274d8ef854146ed42274ab4a304d7c33d43ddb9a55d9d4d90252426"),
    )),
})

FACT_KEYS = ("scope", "subject", "modality", "term_kind", "target_term", "question_as_of",
             "evaluation_date", "observation_date", "program_access")
CONTRACT = {
    "uf-clas-cs": (
        "RESTRICTED_MAJOR", "University of Florida", "Florida College System institution",
        {"UNKNOWN": "College of Liberal Arts and Sciences"},
    ),
    "irsc->ucf": (
        "INSTITUTION_PARTNER", "University of Central Florida", "Indian River State College",
        {"NOT_LIMITED_ACCESS": "Institutional General Admission", "LIMITED_ACCESS": "Limited-Access Major Unit",
         "UNKNOWN": "Unspecified Receiving Unit"},
    ),
}
class _DevelopmentCourseState(Enum):
    COMPLETED = tp.CourseStatus.COMPLETE
    NOT_COMPLETED = tp.CourseStatus.MISSING
    UNKNOWN = tp.CourseStatus.UNKNOWN


class _SourceOrigin(Enum):
    official_verified = "official_verified"
    synthetic_qualification = "synthetic_qualification"


def digest(raw):
    return sha256(raw).hexdigest()


def _typed_fingerprint(record):
    def encode(value):
        if isinstance(value, Enum):
            return {"type": type(value).__name__, "name": value.name}
        if type(value) is date:
            return {"type": "date", "value": value.isoformat()}
        if type(value) in (tp.Clause, tp.Term, tp.Checklist):
            return {"type": type(value).__name__,
                    "fields": {field.name: getattr(value, field.name) for field in fields(value)}}
        raise TypeError(f"Unsupported fingerprint type: {type(value).__name__}")

    return digest(json.dumps(record, sort_keys=True, separators=(",", ":"), default=encode).encode())


def clause_fingerprint(clause):
    """Canonical, type-preserving digest of the entire reviewed clause and its provenance."""
    if type(clause) is not tp.Clause:
        raise ValueError("Expected a typed Clause")
    return _typed_fingerprint(clause)


def checklist_fingerprint(checklist):
    """Bind every required course, alternative, controlling role reference and scope field."""
    if type(checklist) is not tp.Checklist:
        raise ValueError("Expected a typed Checklist")
    return _typed_fingerprint(checklist)


def _claims(registry, contacts, captures, reviewed_claims):
    """Check each clause before introducing it to the evaluator's scope and cutoff gates."""
    admitted, issues = {}, {}
    for tag, contact in contacts.items():
        candidates = [clause for clause in registry.clauses if clause.source_id == tag]
        matching = [clause for clause in candidates if (
            clause.source_url, clause.source_sha256, _iso(clause.publication_date),
            _iso(clause.last_modified_date), _iso(clause.source_observed_date),
        ) == (
            contact["url"], contact["sha256"], contact["publication_date"],
            contact["last_modified_date"], contact["source_observed_date"],
        )]
        raw = captures.get(tag)
        if not candidates:
            issues[tag] = "SOURCE_NOT_REGISTERED"
        elif contact["http_status"] != 200 or contact["source_origin"] != "official_verified" \
                or contact["is_official_source"] is not True:
            issues[tag] = "CONTEXT_WITHOUT_VERIFIED_CAPTURE"
        elif not matching:
            issues[tag] = "CAPTURE_METADATA_MISMATCH"
        elif raw is None:
            issues[tag] = "CAPTURE_BYTES_MISSING"
        elif not isinstance(raw, bytes) or len(raw) != contact["bytes"] or digest(raw) != contact["sha256"]:
            issues[tag] = "CAPTURE_BYTES_MISMATCH"
        else:
            admitted[tag] = tuple(clause for clause in matching if clause.clause_id in reviewed_claims
                                  and reviewed_claims[clause.clause_id].matches(clause, contact["section"], raw))
            if len(admitted[tag]) != len(matching):
                issues[tag] = "CLAIM_SPAN_NOT_VERIFIED"
    return admitted, issues


def _reviewed_checklists(checklists, admitted, reviews):
    clauses = {clause.clause_id: clause for group in admitted.values() for clause in group}
    for checklist in checklists:
        identity = (checklist.scope, checklist.subject)
        fingerprint = checklist_fingerprint(checklist)
        required = ((checklist.course_list_clause_id, "UF_COURSE_LIST"),
                    (checklist.term_clause_id, "UF_PHY2_TERM_RULE"))
        if all(
            clause_id in clauses
            and (clauses[clause_id].scope, clauses[clause_id].subject) == identity
            and clauses[clause_id].role == role
            and reviews[clause_id].checklist_sha256 == fingerprint
            for clause_id, role in required
        ):
            yield checklist


def _iso(value):
    return value.isoformat() if value is not None else None


def _case_fields(row):
    data = row["facts"]

    def checked(field, parser, value):
        try:
            return parser(value)
        except (TypeError, ValueError) as exc:
            raise ValueError(f"{row['case_id']}.{field}: {exc}") from None

    def string(value):
        if not isinstance(value, str) or not value.strip():
            raise ValueError("expected a nonempty string")
        return value

    def object_(value):
        if not isinstance(value, dict):
            raise ValueError("expected an object")
        return value

    def enum(field, kind, value, *, unsupported=None):
        value = checked(field, string, value)
        return None if value == unsupported else checked(field, lambda name: tp._enum(kind, name), value)

    for field in ("subject", "route", "sending_institution", "receiving_institution", "receiving_unit"):
        checked(field, string, data[field])
    checked("source_origin", lambda value: tp._enum(_SourceOrigin, value), data["source_origin"])
    if "scope_notice" in data:
        checked("scope_notice", string, data["scope_notice"])
    artifact = data["pre_cutoff_artifact_sha256"]
    if artifact is not None:
        checked("pre_cutoff_artifact_sha256", string, artifact)
        # The frozen synthetic archive scenario carries a fixture marker, never an admissible digest.
        synthetic = data["source_origin"] == "synthetic_qualification" and artifact == "synthetic-sha256-uf-archive-20260210-0001"
        if not synthetic and not tp._is_sha256(artifact):
            raise ValueError(f"{row['case_id']}.pre_cutoff_artifact_sha256: expected 64 lowercase hex characters")
    tags = data["source_tags"]
    if not isinstance(tags, list) or any(not isinstance(tag, str) or not tag.strip() for tag in tags) \
            or len(set(tags)) != len(tags):
        raise ValueError(f"{row['case_id']}.source_tags: expected unique nonempty strings")
    question = data["question"]
    if question == "SELECTED_COURSE_CHECKLIST":
        question = "REQUIRED_COURSE_CHECKLIST"
    typed = {"case_id": row["case_id"], "subject": data["subject"],
             "question": enum("question", tp.Question, question)}
    for field, kind in (("scope", tp.Scope), ("modality", tp.Modality), ("term_kind", tp.TermKind),
                        ("question_as_of", tp.AsOf), ("program_access", tp.ProgramAccess)):
        typed[field] = enum(field, kind, data[field])
    typed["target_term"] = checked("target_term", tp.parse_term, data["target_term"]) if data["target_term"] is not None else None
    for field in ("evaluation_date", "observation_date", "evidence_cutoff_date"):
        if field in data:
            typed[field] = checked(field, tp.parse_date, data[field])
    checked("unmodeled_context", object_, data["unmodeled_context"])
    typed["unmodeled_facts"] = tuple(sorted(data["unmodeled_context"].items()))
    courses = checked("coursework", object_, data["coursework"])
    typed["course_statuses"] = tuple(
        (checked("coursework", tp._course_code, code),
         enum(f"coursework.{code}", _DevelopmentCourseState, status).value)
        for code, status in courses.items()
    )
    award = data["award"]
    checked("award", lambda value: tp._exact_keys(value, ("kind", "status", "award_term"), "development award"), award)
    kind = enum("award.kind", tp.AwardKind, award["kind"], unsupported="AS_STATEWIDE_ARTICULATED")
    status = enum("award.status", tp.AwardStatus, award["status"], unsupported="EXPECTED")
    term = checked("award.award_term", tp.parse_term, award["award_term"]) if award["award_term"] is not None else None
    typed["award"] = tp.Award(kind, status, award_term=term) if kind is not None and status is not None else None
    return typed


def _case(row, fields, admitted, issues, checklists):
    data = row["facts"]
    tags = data["source_tags"]
    source_issues = {tag: issues.get(tag, "SOURCE_NOT_REGISTERED") for tag in tags
                     if tag not in admitted or tag in issues}
    projected = {"case_id": row["case_id"], "fact_hash": row["fact_hash"], "source_issues": source_issues,
                 "bound_clause_ids": [], "output": None}

    def unsupported(reason):
        return {**projected, "status": reason}

    if data["source_origin"] != "official_verified" or data["pre_cutoff_artifact_sha256"] is not None:
        return unsupported("UNSUPPORTED_SYNTHETIC_OR_UNVERIFIED_ARTIFACT")
    contract = CONTRACT.get(data["subject"])
    if contract is None or (data["scope"], data["receiving_institution"], data["sending_institution"]) != contract[:3] \
            or data["route"] != data["subject"] or contract[3].get(data["program_access"]) != data["receiving_unit"]:
        return unsupported("UNSUPPORTED_INSTITUTION_SCOPE")
    if fields["award"] is None:
        return unsupported("UNSUPPORTED_AWARD_INPUT")
    scope = fields["scope"]
    if fields["question"] not in tp.SUPPORTED_QUESTIONS.get(scope, ()):
        return unsupported("UNSUPPORTED_QUESTION")
    subjects = (scope, data["subject"])
    clauses = []
    for tag in tags:
        selected = [clause for clause in admitted.get(tag, ()) if (clause.scope, clause.subject) == subjects]
        if not selected and admitted.get(tag):
            source_issues[tag] = "SOURCE_OUTSIDE_INSTITUTION_SCOPE"
        clauses.extend(selected)

    # Optional rejected contacts stay in the receipt. Only admitted individual clauses can satisfy a required role.
    if not clauses:
        return unsupported("UNSUPPORTED_REQUIRED_EVIDENCE")
    fact = tp.FactRecord(**fields, source_snapshot_ids=tuple(sorted({clause.source_id for clause in clauses})))
    projected["bound_clause_ids"] = sorted(clause.clause_id for clause in clauses)
    scoped = tp.Registry(clauses, checklists)
    answer = tp.evaluate(fact, scoped)
    visible = {clause.clause_id for role in {clause.role for clause in clauses} for clause in scoped.visible(fact, role)[0]}
    cited = set(answer.cited_clause_ids)
    context = set(answer.context_clause_ids)
    context_only = {clause.clause_id for clause in clauses if clause.role in
                    {"ALUMNI_AA", "PROPOSAL", "COMMITTEE_RECOMMENDATION", "RESCISSION"}}
    if not (cited | context) <= visible or cited & context_only or (answer.polarity != "ABSTAIN" and not cited):
        raise ValueError("The evaluator returned a result without exact, visible evidence for its cited roles")
    output = answer.to_json()
    if answer.observation_sensitivity is not None:
        # Preserve the informational reading while keeping its evidence out of this question's receipt.
        output["observation_sensitivity"] = {**answer.observation_sensitivity, "cited_clause_ids": [], "qualifiers": []}
    status = ("UNSUPPORTED_REQUIRED_EVIDENCE" if any(note.startswith("SOURCE_MISSING:") or note == "CHECKLIST_NOT_REGISTERED"
                                                     for note in answer.qualifiers)
              else answer.status.name)
    return {**projected, "status": status, "output": output}


def _validate_contact(contact, index):
    path = f"official_sources[{index}]"
    tp._exact_keys(contact, ("source_id", "url", "sha256", "bytes", "http_status", "section", "source_origin",
                             "is_official_source", "publication_date", "last_modified_date", "source_observed_date"),
                   path, optional=("observed_utc", "page_created_meta_utc", "provenance_limits", "publisher",
                                   "reuse_status", "verified_fact_summary"))
    for field in ("source_id", "url", "section", "source_origin"):
        if not isinstance(contact[field], str) or not contact[field].strip():
            raise ValueError(f"{path}.{field}: expected a nonempty string")
    verified = contact["source_origin"] == "official_verified"
    for field, valid in (("sha256", tp._is_sha256), ("bytes", lambda value: type(value) is int and value > 0),
                         ("http_status", lambda value: type(value) is int and 100 <= value <= 599)):
        value = contact[field]
        if (verified or value is not None) and not valid(value):
            raise ValueError(f"{path}.{field}: invalid capture metadata")
    if type(contact["is_official_source"]) is not bool:
        raise ValueError(f"{path}.is_official_source: expected a boolean")
    for field in ("publication_date", "last_modified_date", "source_observed_date"):
        if contact[field] is not None or field == "source_observed_date":
            try:
                tp.parse_date(contact[field])
            except ValueError as exc:
                raise ValueError(f"{path}.{field}: {exc}") from None


def evaluate_packet(raw, captures, *, expected_sha256, registry=None, reviewed_claims=REVIEWED_CLAIMS):
    """Bind a pinned facts-only packet and evaluate it without opening labels or acquiring captures."""
    if digest(raw) != expected_sha256:
        raise ValueError("Facts packet does not match its release digest")
    packet = tp._strict(raw.decode("utf-8"))
    tp._exact_keys(packet, ("schema_version", "split", "is_synthetic", "contains_labels_or_predictions",
                            "official_sources", "case_count", "cases"), "development packet", optional=(
        "benchmark_id", "authored_date", "pinned_base_commit", "seed", "proven_routes", "no_admissions_or_scholarship_guarantee",
        "synthetic_qualification_sources", "split_designation", "family_count", "distinct_rule_mechanism_count",
    ))
    if (packet["schema_version"], packet["split"]) != ("florida-overnight-facts.v1", "dev") \
            or packet["is_synthetic"] is not True or packet["contains_labels_or_predictions"] is not False:
        raise ValueError("Expected a synthetic, facts-only development packet")
    if not isinstance(packet["official_sources"], list):
        raise ValueError("official_sources: expected a list")
    contacts = {}
    for index, contact in enumerate(packet["official_sources"]):
        _validate_contact(contact, index)
        tag = contact["source_id"]
        if tag in contacts:
            raise ValueError(f"official_sources[{index}].source_id: expected a unique nonempty string")
        contacts[tag] = contact
    cases, ids = [], set()
    if type(packet["case_count"]) is not int or not isinstance(packet["cases"], list) \
            or len(packet["cases"]) != packet["case_count"]:
        raise ValueError("Development case count does not match")
    for row in packet["cases"]:
        tp._exact_keys(row, ("case_id", "split", "is_synthetic", "facts", "fact_hash"), "development case",
                       optional=("family_id", "cluster_id", "variant_index", "mechanism", "stratification_axes",
                                 "seed", "projected_signature_hash"))
        if row["split"] != "dev" or row["is_synthetic"] is not True or not isinstance(row["case_id"], str) \
                or not row["case_id"].strip() or row["case_id"] in ids:
            raise ValueError("Expected distinct synthetic development cases")
        facts = row["facts"]
        tp._exact_keys(facts, (*FACT_KEYS, "route", "sending_institution", "receiving_institution", "receiving_unit",
                               "question", "award", "coursework", "source_origin", "source_tags", "pre_cutoff_artifact_sha256",
                               "unmodeled_context"), f"{row['case_id']}: development facts", optional=("scope_notice", "evidence_cutoff_date"))
        if digest(json.dumps(facts, sort_keys=True, separators=(",", ":")).encode()) != row["fact_hash"]:
            raise ValueError(f"{row['case_id']}.fact_hash: case facts do not match their digest")
        cases.append((row, _case_fields(row)))
        ids.add(row["case_id"])
    registry = tp.default_registry() if registry is None else tp.Registry(
        tuple(map(replace, registry.clauses)), tuple(map(replace, registry.checklists)))
    reviews = dict(reviewed_claims)
    admitted, issues = _claims(registry, contacts, dict(captures), reviews)
    checklists = tuple(_reviewed_checklists(registry.checklists, admitted, reviews))
    rows = [_case(row, fields, admitted, issues, checklists) for row, fields in cases]
    bindings = {clause.clause_id: {"source_id": clause.source_id, "capture_sha256": clause.source_sha256,
                                   "clause_sha256": clause_fingerprint(clause)}
                for clauses in admitted.values() for clause in clauses}
    return {"facts_sha256": expected_sha256, "clause_bindings": bindings,
            "counts": dict(Counter(row["status"] for row in rows)), "rows": rows}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("facts", type=Path)
    parser.add_argument("--sha256", required=True, help="approved facts packet SHA-256")
    parser.add_argument("--capture", action="append", default=[], metavar="SOURCE_ID=PATH")
    args = parser.parse_args(argv)
    capture_paths = {}
    for item in args.capture:
        source, separator, path = item.partition("=")
        if not separator or not source or not path or source in capture_paths:
            parser.error("capture options require unique SOURCE_ID=PATH bindings")
        capture_paths[source] = Path(path)
    captures = ((source, path.read_bytes()) for source, path in capture_paths.items())
    print(json.dumps(evaluate_packet(args.facts.read_bytes(), captures, expected_sha256=args.sha256),
                     indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
