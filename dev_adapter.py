"""Evaluate a synthetic development facts packet against exact reviewed clause captures."""

import argparse
from collections import Counter
from dataclasses import dataclass, fields, replace
from datetime import date, datetime
from enum import Enum
from hashlib import sha256
import json
from pathlib import Path
import re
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

    def binds(self, clause, section):
        artifact = clause.pre_cutoff_artifact_sha256
        return (clause.provenance_status == "FROZEN_PACKET" and self.section == section and bool(self.spans)
                and (artifact is None or tp._is_sha256(artifact)) and self.clause_sha256 == clause_fingerprint(clause))

    def matches(self, clause, section, content):
        return self.binds(clause, section) and all(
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

SYNTHETIC_ARCHIVE_MARKER = "synthetic-sha256-uf-archive-20260210-0001"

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
    IN_PROGRESS = tp.CourseStatus.IN_PROGRESS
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
    admitted, issues, unresolved, archives = {}, {}, {}, {}
    archive_only = set()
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
            continue
        if contact["http_status"] != 200 or contact["source_origin"] != "official_verified" \
                or contact["is_official_source"] is not True:
            issues[tag] = "CONTEXT_WITHOUT_VERIFIED_CAPTURE"
            continue
        if not matching:
            issues[tag] = "CAPTURE_METADATA_MISMATCH"
            continue
        current = isinstance(raw, bytes) and len(raw) == contact["bytes"] and digest(raw) == contact["sha256"]
        if not current:
            issues[tag] = "CAPTURE_BYTES_MISSING" if raw is None else "CAPTURE_BYTES_MISMATCH"
        else:
            admitted[tag] = []
        section = contact["section"]
        for clause in matching:
            key = clause.clause_id
            review = reviewed_claims.get(key)
            if review is None or not review.binds(clause, section):
                continue
            observed = current and review.matches(clause, section, raw)
            artifact = registry.verified_artifact(clause, date.max)
            archived = artifact is not None and review.matches(clause, section, artifact.content)
            if archived:
                archives[key] = artifact
                if not observed:
                    archive_only.add(key)
            if observed or archived:
                admitted.setdefault(tag, []).append(clause)
            elif clause.role == "RESCISSION" or clause.role not in tp.CONTEXT_ONLY_ROLES:
                unresolved.setdefault(tag, []).append(clause)
        if current and len(admitted[tag]) != len(matching):
            issues[tag] = "CLAIM_SPAN_NOT_VERIFIED"
    return admitted, issues, unresolved, archives, archive_only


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
        synthetic = data["source_origin"] == "synthetic_qualification" and artifact == SYNTHETIC_ARCHIVE_MARKER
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


def _case_input_issue(data, fields):
    if data["source_origin"] != "official_verified" or data["pre_cutoff_artifact_sha256"] is not None:
        return "UNSUPPORTED_SYNTHETIC_OR_UNVERIFIED_ARTIFACT"
    contract = CONTRACT.get(data["subject"])
    if (
        contract is None
        or (data["scope"], data["receiving_institution"], data["sending_institution"]) != contract[:3]
        or data["route"] != data["subject"]
        or contract[3].get(data["program_access"]) != data["receiving_unit"]
    ):
        return "UNSUPPORTED_INSTITUTION_SCOPE"
    if fields["award"] is None:
        return "UNSUPPORTED_AWARD_INPUT"
    if fields["question"] not in tp.SUPPORTED_QUESTIONS.get(fields["scope"], ()):
        return "UNSUPPORTED_QUESTION"
    return None


def _bind_case_clauses(tags, subject, admitted, unresolved, source_issues):
    clauses, unresolved_controls = [], []
    for tag in tags:
        registered = admitted.get(tag, ())
        selected = [clause for clause in registered if (clause.scope, clause.subject) == subject]
        if not selected and registered:
            source_issues[tag] = "SOURCE_OUTSIDE_INSTITUTION_SCOPE"
        clauses.extend(selected)
        # Reviewed metadata without verified wording can only block the matching control lookup.
        unresolved_controls.extend(clause for clause in unresolved.get(tag, ())
                                   if (clause.scope, clause.subject) == subject)
    return clauses, unresolved_controls


def _verify_case_citations(answer, fact, scoped, clauses):
    roles = {clause.role for clause in clauses}
    visible = {clause.clause_id for role in roles for clause in scoped.visible(fact, role)[0]}
    cited = set(answer.cited_clause_ids)
    context = set(answer.context_clause_ids)
    context_only = {clause.clause_id for clause in clauses if clause.role in tp.CONTEXT_ONLY_ROLES}
    if not (cited | context) <= visible or cited & context_only or (answer.polarity != "ABSTAIN" and not cited):
        raise ValueError("The evaluator returned a result without exact, visible evidence for its cited roles")


def _case(row, fields, admitted, issues, checklists, unresolved, archives, archive_only):
    data = row["facts"]
    tags = data["source_tags"]
    admitted_without_issues = admitted.keys() - issues.keys()
    source_issues = {tag: issues.get(tag, "SOURCE_NOT_REGISTERED") for tag in tags
                     if tag not in admitted_without_issues}
    projected = {"case_id": row["case_id"], "fact_hash": row["fact_hash"], "source_issues": source_issues,
                 "bound_clause_ids": [], "output": None}

    issue = _case_input_issue(data, fields)
    if issue is not None:
        return {**projected, "status": issue}
    clauses, unresolved_controls = _bind_case_clauses(tags, (fields["scope"], data["subject"]), admitted, unresolved,
                                                      source_issues)
    if not clauses and not unresolved_controls:
        return {**projected, "status": "UNSUPPORTED_REQUIRED_EVIDENCE"}
    fact = tp.FactRecord(**fields, source_snapshot_ids=tuple(sorted({clause.source_id for clause in clauses})))
    projected["bound_clause_ids"] = sorted(clause.clause_id for clause in clauses)
    scoped = tp.Registry(clauses, checklists,
                         (archives[clause.clause_id] for clause in clauses if clause.clause_id in archives),
                         unresolved_controls=unresolved_controls, archive_only=archive_only, reviewed_archive_ids=archives)
    answer = tp.evaluate_exact(fact, scoped)
    return _project_case_answer(projected, answer, fact, scoped, clauses)


def _project_case_answer(projected, answer, fact, scoped, clauses):
    missing_wording = any(note.startswith("EXACT_CUTOFF_WORDING_UNAVAILABLE:") for note in answer.qualifiers)
    if not clauses and not missing_wording:
        return {**projected, "status": "UNSUPPORTED_REQUIRED_EVIDENCE"}
    _verify_case_citations(answer, fact, scoped, clauses)
    output = answer.to_json()
    if answer.observation_sensitivity is not None:
        # Preserve the informational reading while keeping its evidence out of this question's receipt.
        output["observation_sensitivity"] = {**answer.observation_sensitivity, "cited_clause_ids": [], "qualifiers": []}
    required_evidence_missing = missing_wording or any(
        note.startswith(("SOURCE_MISSING:", "EXACT_REQUIRED_CONTROL_UNAVAILABLE:")) or note == "CHECKLIST_NOT_REGISTERED"
        for note in answer.qualifiers)
    status = "UNSUPPORTED_REQUIRED_EVIDENCE" if required_evidence_missing else answer.status.name
    return {**projected, "status": status, "output": output}


def _validate_contact(contact, index, *, synthetic=False):
    group = "synthetic_qualification_sources" if synthetic else "official_sources"
    path = f"{group}[{index}]"

    def require(field, valid, message):
        if not valid:
            raise ValueError(f"{path}.{field}: {message}")

    _validate_contact_schema(contact, path, synthetic, require)
    for field in ("publication_date", "last_modified_date", "source_observed_date"):
        if contact[field] is not None or field == "source_observed_date":
            _parse_contact_date(path, field, contact[field], tp.parse_date)

    if synthetic:
        artifact = contact["pre_cutoff_artifact_sha256"]
        require("pre_cutoff_artifact_sha256", artifact is None or artifact == SYNTHETIC_ARCHIVE_MARKER
                or tp._is_sha256(artifact), "expected null, the synthetic archive marker or a lowercase SHA-256")
        return

    _validate_official_contact(contact, path, require)


def _validate_contact_schema(contact, path, synthetic, require):
    common = ("source_id", "source_origin", "is_official_source", "publication_date",
              "last_modified_date", "source_observed_date")
    if synthetic:
        tp._exact_keys(contact, (*common, "synthetic_source_notice", "summary", "pre_cutoff_artifact_sha256"), path)
        text_fields = ("source_id", "synthetic_source_notice", "summary")
        origins = ("synthetic_qualification",)
    else:
        tp._exact_keys(contact, (*common, "url", "section", "sha256", "bytes", "http_status"), path,
                       optional=("observed_utc", "page_created_meta_utc", "provenance_limits", "publisher",
                                 "reuse_status", "verified_fact_summary"))
        text_fields = ("source_id", "url", "section", "publisher", "reuse_status", "verified_fact_summary")
        origins = ("official_verified", "official_registry_report_only")

    for field in text_fields:
        if field in contact:
            value = contact[field]
            require(field, isinstance(value, str) and value.strip(), "expected a nonempty string")
    require("source_origin", contact["source_origin"] in origins, f"expected one of {', '.join(origins)}")
    require("is_official_source", contact["is_official_source"] is (not synthetic),
            f"expected {'false' if synthetic else 'true'}")


def _parse_contact_date(path, field, value, parser):
    try:
        return parser(value)
    except ValueError as exc:
        raise ValueError(f"{path}.{field}: {exc}") from None


def _validate_official_contact(contact, path, require):
    verified = contact["source_origin"] == "official_verified"
    for field, valid in (("sha256", tp._is_sha256), ("bytes", lambda value: type(value) is int and value > 0),
                         ("http_status", lambda value: type(value) is int and 100 <= value <= 599)):
        require(field, valid(contact[field]) if verified else contact[field] is None,
                "invalid capture metadata" if verified else "expected null for a report-only contact")
    _validate_capture_timestamps(contact, path, verified, require)
    _validate_contact_provenance(contact, verified, require)


def _validate_contact_provenance(contact, verified, require):
    if "provenance_limits" in contact:
        limits = contact["provenance_limits"]
        require("provenance_limits", isinstance(limits, list) and all(
            isinstance(item, str) and item.strip() for item in limits), "expected a list of nonempty strings")
    if "reuse_status" in contact:
        expected = "public_official_webpage_citation_only" if verified else "registry_report_only_citation"
        require("reuse_status", contact["reuse_status"] == expected, f"expected {expected}")


def _validate_capture_timestamps(contact, path, verified, require):
    for field in ("observed_utc", "page_created_meta_utc"):
        if field not in contact:
            continue
        value = contact[field]
        if field == "observed_utc" and not verified:
            require(field, value is None, "expected null for a report-only contact")
        elif value is not None or field == "observed_utc":
            require(field, isinstance(value, str) and re.fullmatch(
                r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]{1,6})?(?:Z|\+00:00)", value),
                "expected an ISO UTC timestamp")
            timestamp = _parse_contact_date(path, field, value, datetime.fromisoformat)
            if field == "observed_utc":
                require(field, timestamp.date().isoformat() == contact["source_observed_date"],
                        "must agree with source_observed_date")


def _packet_contacts(packet, cases):
    official, seen = {}, set()
    for group in ("official_sources", "synthetic_qualification_sources"):
        contacts = packet.get(group, [])
        if not isinstance(contacts, list):
            raise ValueError(f"{group}: expected a list")
        synthetic = group == "synthetic_qualification_sources"
        for index, contact in enumerate(contacts):
            tag = contact.get("source_id") if isinstance(contact, dict) else None
            try:
                _validate_contact(contact, index, synthetic=synthetic)
                if tag in seen:
                    raise ValueError(f"{group}[{index}].source_id: expected a unique nonempty string")
            except ValueError as exc:
                affected = [row["case_id"] for row, _ in cases if tag in row["facts"]["source_tags"]]
                suffix = f" (cases: {', '.join(affected)})" if affected else ""
                raise ValueError(f"{exc}{suffix}") from None
            seen.add(tag)
            if not synthetic:
                official[tag] = contact
    return official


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
    contacts = _packet_contacts(packet, cases)
    registry = tp.default_registry() if registry is None else tp.Registry(
        tuple(map(replace, registry.clauses)), tuple(map(replace, registry.checklists)), registry._artifacts.values(),
        reviewed_archive_ids=registry._reviewed_archive_ids)
    reviews = dict(reviewed_claims)
    admitted, issues, unresolved, archives, archive_only = _claims(registry, contacts, dict(captures), reviews)
    checklists = tuple(_reviewed_checklists(registry.checklists, admitted, reviews))
    rows = [_case(row, fields, admitted, issues, checklists, unresolved, archives, archive_only) for row, fields in cases]
    bindings = {}
    for clauses in admitted.values():
        for clause in clauses:
            key = clause.clause_id
            binding = dict(source_id=clause.source_id, capture_sha256=clause.source_sha256,
                           clause_sha256=clause_fingerprint(clause))
            if key in archives:
                binding.update(pre_cutoff_artifact_sha256=archives[key].sha256,
                               pre_cutoff_artifact_date=_iso(archives[key].captured_date))
                if key in archive_only:
                    binding["capture_sha256"] = binding["pre_cutoff_artifact_sha256"]
            bindings[key] = binding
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
    try:
        result = evaluate_packet(args.facts.read_bytes(), captures, expected_sha256=args.sha256)
    except (ValueError, OSError) as error:
        parser.error(str(error))
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
