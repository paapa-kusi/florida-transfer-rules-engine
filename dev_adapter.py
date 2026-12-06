"""Evaluate a synthetic development facts packet against exact reviewed clause captures."""

import argparse
from collections import Counter
from dataclasses import asdict, dataclass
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

    def __post_init__(self):
        object.__setattr__(self, "spans", tuple(tuple(span) for span in self.spans))

    def matches(self, clause, section, content):
        return clause.provenance_status == "FROZEN_PACKET" and self.section == section \
            and self.clause_sha256 == clause_fingerprint(clause) and bool(self.spans) and all(
            0 <= start < end <= len(content) and digest(content[start:end]) == expected
            for start, end, expected in self.spans
        )


IRSC_PAGE_SECTION = "DirectConnect to UCF program overview, footnote, and A.S. eligibility note"
# Independently pin the complete reviewed clause, including its scope, authority and dates.
# These spans were reviewed against the surviving exact bytes in the local reconciliation vault.
REVIEWED_CLAIMS = MappingProxyType({
    "IRSC-DC-LEGAL-GUARANTEE-AND-PROGRAM-SCOPE": ClaimSpans("631bf1d807c11f6ec82a0c54e716c56a76f88b62d43aafef644e8eee9e9f589b", IRSC_PAGE_SECTION, (
        (301960, 302069, "da97160bbf282da7668eb93d9b773b9693136a80f125997b25b1e53c771d4fbf"),
        (311867, 312072, "b60a019492da5019eaa7d31f7f70cbef38ef373a1a324c27f41e07bed821d1b7"),
    )),
    "IRSC-DC-LEGAL-AS-NONE-CURRENTLY": ClaimSpans("2e910c918155aab9103607c63e69d447fb0b9acc6d419b22011aaff8786ed8af", IRSC_PAGE_SECTION, (
        (312153, 312294, "c1abe35f7337ad58e1b379186c1f2ce6b5cb6bd2d15c1052b9620a9fb0e502e7"),
    )),
    "IRSC-DC-ALUMNI-HISTORICAL-AA": ClaimSpans("473037506d7054c068e68a2fac3e4680ad33ba5334077a3b28bbdc0e0cbf43c2", "Partnership announcement body", (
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
COURSE_STATES = {"COMPLETED": "COMPLETE", "NOT_COMPLETED": "MISSING", "UNKNOWN": "UNKNOWN"}


def digest(raw):
    return sha256(raw).hexdigest()


def clause_fingerprint(clause):
    """Canonical digest of the entire reviewed clause and its provenance."""
    payload = json.dumps(asdict(clause), sort_keys=True, separators=(",", ":"),
                         default=lambda value: value.name if isinstance(value, Enum) else value.isoformat())
    return digest(payload.encode())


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


def _iso(value):
    return value.isoformat() if value is not None else None


def _case(row, admitted, issues, registry):
    data = row["facts"]
    tags = data["source_tags"]
    if (not isinstance(tags, list) or any(not isinstance(tag, str) or not tag for tag in tags)
            or len(set(tags)) != len(tags)):
        raise ValueError("source_tags must contain unique nonempty strings")
    source_issues = {tag: issues.get(tag, "SOURCE_NOT_REGISTERED") for tag in tags
                     if tag not in admitted or tag in issues}
    projected = {"case_id": row["case_id"], "source_issues": source_issues, "bound_clause_ids": [], "output": None}

    def unsupported(reason):
        return {**projected, "status": reason}

    if data["source_origin"] != "official_verified" or data["pre_cutoff_artifact_sha256"] is not None:
        return unsupported("UNSUPPORTED_SYNTHETIC_OR_UNVERIFIED_ARTIFACT")
    contract = CONTRACT.get(data["subject"])
    if contract is None or (data["scope"], data["receiving_institution"], data["sending_institution"]) != contract[:3] \
            or data["route"] != data["subject"] or contract[3].get(data["program_access"]) != data["receiving_unit"]:
        return unsupported("UNSUPPORTED_INSTITUTION_SCOPE")
    award = data["award"]
    tp._exact_keys(award, ("kind", "status", "award_term"), "development award")
    if award["kind"] not in tp.AwardKind.__members__ or award["status"] not in tp.AwardStatus.__members__:
        return unsupported("UNSUPPORTED_AWARD_INPUT")
    question = data["question"]
    if question == "SELECTED_COURSE_CHECKLIST":
        question = "REQUIRED_COURSE_CHECKLIST"
    scope = tp.Scope[data["scope"]]
    if tp.Question.__members__.get(question) not in tp.SUPPORTED_QUESTIONS[scope]:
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
    fact = tp.FactRecord.from_json({
        **{key: data[key] for key in FACT_KEYS}, "case_id": row["case_id"], "question": question,
        **({"evidence_cutoff_date": data["evidence_cutoff_date"]} if "evidence_cutoff_date" in data else {}),
        "award": {**award, "award_month": None},
        "physics_ii_lecture": "UNKNOWN", "physics_ii_lab": "UNKNOWN",
        "unmodeled_facts": data["unmodeled_context"], "source_snapshot_ids": sorted({c.source_id for c in clauses}),
        "course_statuses": {code: COURSE_STATES[status] for code, status in data["coursework"].items()},
    })
    projected["bound_clause_ids"] = sorted(clause.clause_id for clause in clauses)
    scoped = tp.Registry(clauses, registry.checklists)
    answer = tp.evaluate(fact, scoped)
    visible = {clause.clause_id for role in {clause.role for clause in clauses} for clause in scoped.visible(fact, role)[0]}
    cited = set(answer.cited_clause_ids)
    context = set(answer.context_clause_ids)
    context_only = {clause.clause_id for clause in clauses if clause.role in
                    {"ALUMNI_AA", "PROPOSAL", "COMMITTEE_RECOMMENDATION", "RESCISSION"}}
    if not (cited | context) <= visible or cited & context_only or (answer.polarity != "ABSTAIN" and not cited):
        raise ValueError("The evaluator returned a result without exact, visible evidence for its cited roles")
    if any(note.startswith("SOURCE_MISSING:") for note in answer.qualifiers):
        return {**unsupported("UNSUPPORTED_REQUIRED_EVIDENCE"), "output": answer.to_json()}
    return {**projected, "status": answer.status.name, "output": answer.to_json()}


def evaluate_packet(raw, captures, *, expected_sha256, registry=None, reviewed_claims=REVIEWED_CLAIMS):
    """Bind a pinned facts-only packet and evaluate it without opening labels or acquiring captures."""
    if digest(raw) != expected_sha256:
        raise ValueError("Facts packet does not match its release digest")
    packet = tp._strict(raw.decode("utf-8"))
    if (packet["schema_version"], packet["split"]) != ("florida-overnight-facts.v1", "dev") \
            or packet["is_synthetic"] is not True or packet["contains_labels_or_predictions"] is not False:
        raise ValueError("Expected a synthetic, facts-only development packet")
    tp._exact_keys(packet, ("schema_version", "split", "is_synthetic", "contains_labels_or_predictions",
                            "official_sources", "case_count", "cases"), "development packet", optional=(
        "benchmark_id", "authored_date", "pinned_base_commit", "seed", "proven_routes", "no_admissions_or_scholarship_guarantee",
        "synthetic_qualification_sources", "split_designation", "family_count", "distinct_rule_mechanism_count",
    ))
    contacts = {contact["source_id"]: contact for contact in packet["official_sources"]}
    if len(contacts) != len(packet["official_sources"]):
        raise ValueError("Duplicate source ID")
    for contact in contacts.values():
        tp._exact_keys(contact, ("source_id", "url", "sha256", "bytes", "http_status", "section", "source_origin",
                                 "is_official_source", "publication_date", "last_modified_date", "source_observed_date"), "source contact",
                       optional=("observed_utc", "page_created_meta_utc", "provenance_limits",
                                 "publisher", "reuse_status", "verified_fact_summary"))
    registry = tp.default_registry() if registry is None else tp.Registry(registry.clauses, registry.checklists)
    admitted, issues = _claims(registry, contacts, dict(captures), dict(reviewed_claims))
    rows, ids = [], set()
    if not isinstance(packet["cases"], list) or len(packet["cases"]) != packet["case_count"]:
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
                               "unmodeled_context"), "development facts", optional=("scope_notice", "evidence_cutoff_date"))
        if digest(json.dumps(facts, sort_keys=True, separators=(",", ":")).encode()) != row["fact_hash"]:
            raise ValueError("Case facts do not match their digest")
        rows.append(_case(row, admitted, issues, registry))
        ids.add(row["case_id"])
    return {"facts_sha256": expected_sha256, "counts": dict(Counter(row["status"] for row in rows)), "rows": rows}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("facts", type=Path)
    parser.add_argument("--sha256", required=True, help="approved facts packet SHA-256")
    parser.add_argument("--capture", action="append", default=[], metavar="SOURCE_ID=PATH")
    args = parser.parse_args(argv)
    captures = {}
    for item in args.capture:
        source, separator, path = item.partition("=")
        if not separator or not source or not path or source in captures:
            parser.error("capture options require unique SOURCE_ID=PATH bindings")
        captures[source] = Path(path).read_bytes()
    print(json.dumps(evaluate_packet(args.facts.read_bytes(), captures, expected_sha256=args.sha256),
                     indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
