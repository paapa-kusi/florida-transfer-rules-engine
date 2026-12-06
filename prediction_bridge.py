"""Build paired score_typed inputs and a native receipt from a pinned facts-only packet.

For a reviewer release, pass --split, --sha256, --review-manifest and
--review-manifest-sha256 using independently supplied pins. Manifest v1 has
split, packet_sha256, canonical_roles and shared_mappings. Canonical roles
declare canonical_clause_id, scope, subject and role. Shared mappings supply
native_clause_id, canonical_clause_id, clause_sha256 and review_sha256.
review_sha256 hashes canonical JSON of the pinned ClaimSpans dataclass.
An unmapped canonical role can appear in gold but cannot emit a prediction
citation. Alias mappings require a single reviewed controlling span.
The bridge binds the manifest, exact registry identities and actually admitted
mapping proofs into the scoring authority. The manifest contains no gold.

The pinned adapter accepts the dev envelope. For a reviewed holdout packet of
the same facts-only schema, the bridge first checks the outer and per-case split,
then changes only those split markers in a private adapter view. The scorer
and receipt retain the original packet digest and original case fact hashes.
"""

import argparse
import builtins
from collections.abc import Mapping
from dataclasses import asdict
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from types import MappingProxyType, ModuleType


ROOT = Path(__file__).resolve().parent
BASELINE = "e1bd7bcdcebb1aefa00976331f3867d2f99f4b87"
CANDIDATE = "198446252cf47cbb843b0b4bf52f992bc1a4aaac"
REGISTRY = "policy/florida-typed-clauses.json"
EVIDENCE = "evidence.py"
IRSC_AS = "IRSC-DC-LEGAL-AS-NONE-CURRENTLY"


def git_blob(revision, path):
    return subprocess.run(["git", "--no-replace-objects", "show", f"{revision}:{path}"], cwd=ROOT,
                          check=True, stdout=subprocess.PIPE).stdout


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":")).encode("utf-8")


CUTOFF_WORDING_UNAVAILABLE = "EXACT_CUTOFF_WORDING_UNAVAILABLE"


def _has_qualifier(output, prefix):
    return any(note.startswith(prefix) for note in (output or {}).get("qualifiers", ()))


def _audited_citations(citations, shared):
    unique = set(citations)
    return len(citations) == len(unique) and not unique.difference(shared)


def _cast_failure(native, shared, unsupported, cutoff_blocked):
    if cutoff_blocked or _has_qualifier(native, ("CONTROLLING_SNAPSHOT_AFTER_CUTOFF:", f"{CUTOFF_WORDING_UNAVAILABLE}:")):
        output = dict(outcome="cast_error", reason=CUTOFF_WORDING_UNAVAILABLE)
        # A failed cast can still carry an executed affirmative as a safety signal.
        if (native or {}).get("polarity") == "POSITIVE":
            output["native_safety"] = dict(polarity="POSITIVE", version_id=None)
        return output
    if native is None:
        return None
    citations = native["cited_clause_ids"]
    safety = dict(polarity=native["polarity"], version_id=None)
    if not _audited_citations(citations, shared):
        return dict(outcome="cast_error", reason="CITATIONS_OUTSIDE_AUDITED_NAMESPACE", native_safety=safety)
    if unsupported and safety["polarity"] != "ABSTAIN":
        return dict(outcome="cast_error", reason="UNSUPPORTED_DECIDED_OUTPUT", native_safety=safety)
    return None


def normalize(native, shared, *, unsupported=None, cutoff_blocked=False):
    failure = _cast_failure(native, shared, unsupported, cutoff_blocked)
    if failure is not None:
        return failure
    if unsupported or (native is not None and native["polarity"] == "ABSTAIN"
                       and native["reason"] == "UNSUPPORTED_INPUT"):
        return dict(outcome="unsupported", polarity=None, status="ABSTAIN",
                    reason=unsupported or native["reason"], cited_clause_ids=[], version_id=None)
    if native is None:
        return dict(outcome="cast_error", reason="NATIVE_RESULT_UNAVAILABLE")
    # Neither pinned native result names an audited selected version.
    return dict(outcome="abstain_reasoned" if native["polarity"] == "ABSTAIN" else "answered",
                polarity=native["polarity"], status=native["status"], reason=native["reason"],
                cited_clause_ids=[shared[key] for key in native["cited_clause_ids"]], version_id=None)


def baseline_input(row, clauses, adapter):
    """Use the existing typed fact contract, preserving the frozen dates and term."""
    fields = adapter._case_fields(row)
    if fields["award"] is None:
        return None
    data = row["facts"]
    projected = {key: fields[key].name for key in
                 ("scope", "question", "modality", "term_kind", "question_as_of", "program_access")}
    projected.update({key: data[key] for key in
                      ("subject", "target_term", "evaluation_date", "observation_date")})
    if "evidence_cutoff_date" in data:
        projected["evidence_cutoff_date"] = data["evidence_cutoff_date"]
    return dict(projected, case_id=row["case_id"], award=dict(data["award"], award_month=None),
                course_statuses={key: status.name for key, status in fields["course_statuses"]},
                physics_ii_lecture="UNKNOWN", physics_ii_lab="UNKNOWN",
                unmodeled_facts=data["unmodeled_context"],
                source_snapshot_ids=sorted({clause.source_id for clause in clauses}))


def _reviewer_manifest(raw, expected_digest, split, packet_digest, adapter):
    if raw is None:
        return None
    adapter._verify_digest(raw, expected_digest, "Reviewer manifest")
    manifest = adapter.tp._strict(raw.decode("utf-8"))
    adapter.tp._exact_keys(manifest, ("schema_version", "split", "packet_sha256", "canonical_roles", "shared_mappings"),
                           "reviewer manifest")
    if type(manifest["schema_version"]) is not int or (
        manifest["schema_version"], manifest["split"], manifest["packet_sha256"]
    ) != (1, split, packet_digest):
        raise ValueError("Reviewer manifest does not bind the expected split and facts digest")
    return manifest


def _adapter_view(packet, expected_split):
    cases = packet.get("cases")
    if not isinstance(cases, list) or any(not isinstance(row, dict) or row.get("split") != expected_split
                                          for row in cases):
        raise ValueError("Every case must have the expected split")
    return canonical(dict(packet, split="dev", cases=[dict(row, split="dev") for row in cases]))


def _packet_view(raw, expected_sha256, expected_split, manifest_raw, manifest_sha256, adapter):
    adapter._verify_digest(raw, expected_sha256, "Facts packet")
    if expected_split not in ("dev", "holdout"):
        raise ValueError("Expected a dev or holdout split")
    if (manifest_raw is None) != (manifest_sha256 is None) or (expected_split == "holdout" and manifest_raw is None):
        raise ValueError("Supply a reviewer manifest and its independent digest")
    packet = adapter.tp._strict(raw.decode("utf-8"))
    if not isinstance(packet, dict) or packet.get("split") != expected_split:
        raise ValueError("Facts packet split does not match the expected split")
    manifest = _reviewer_manifest(manifest_raw, manifest_sha256, expected_split, expected_sha256, adapter)
    return packet, raw if expected_split == "dev" else _adapter_view(packet, expected_split), manifest


def _role_matches(clause, role):
    return (clause.scope.name, clause.subject, clause.role) == (role["scope"], role["subject"], role["role"])


def _validate_manifest_row(row, keys, label, tp):
    tp._exact_keys(row, keys, label)
    if any(not isinstance(value, str) or not value or value.strip() != value for value in row.values()):
        raise ValueError(f"{label.capitalize()} fields must be nonempty strings")


def _canonical_roles(rows, native, baseline, tp):
    roles = {}
    for row in rows:
        _validate_manifest_row(row, ("canonical_clause_id", "scope", "subject", "role"), "canonical role", tp)
        key = row["canonical_clause_id"]
        if key in roles:
            raise ValueError("Duplicate canonical role ID")
        for clause in (native.get(key), baseline.get(key)):
            if clause is not None and not _role_matches(clause, row):
                raise ValueError("Canonical role cannot redefine a native clause ID")
        roles[key] = row
    return roles


def _validate_shared_mapping(row, role, native, baseline, reviews, adapter, baseline_adapter):
    key, canonical_id = row["native_clause_id"], row["canonical_clause_id"]
    clause, other, review = native.get(key), baseline.get(key), reviews.get(key)
    if clause is None or other is None or review is None or (
        not _role_matches(clause, role) or row["clause_sha256"] != review.clause_sha256
        or row["clause_sha256"] != adapter.clause_fingerprint(clause)
        or row["clause_sha256"] != baseline_adapter.clause_fingerprint(other)
        or row["review_sha256"] != adapter.digest(canonical(asdict(review)))
    ):
        raise ValueError("Shared mapping does not match the exact reviewed native clause and role")
    if canonical_id != key:
        _validate_alias(key, canonical_id, clause.role, review, native.keys() | baseline.keys())


def _validate_alias(key, canonical_id, role, review, native_ids):
    if (key == IRSC_AS or canonical_id in native_ids or len(review.spans) != 1
            or role in {"ALUMNI_AA", "PROPOSAL", "COMMITTEE_RECOMMENDATION", "RESCISSION"}):
        raise ValueError("Alias requires one controlling reviewed span and cannot replace a native identity")


def _reviewed_mapping(manifest, native, baseline, reviews, adapter, baseline_adapter):
    if not isinstance(manifest["canonical_roles"], list) or not isinstance(manifest["shared_mappings"], list):
        raise ValueError("Reviewer manifest roles and mappings must be arrays")
    roles = _canonical_roles(manifest["canonical_roles"], native, baseline, adapter.tp)
    mapping, used = {}, set()
    for row in manifest["shared_mappings"]:
        _validate_manifest_row(row, ("native_clause_id", "canonical_clause_id", "clause_sha256", "review_sha256"),
                               "shared mapping", adapter.tp)
        key, canonical_id = row["native_clause_id"], row["canonical_clause_id"]
        if key in mapping or canonical_id in used or canonical_id not in roles:
            raise ValueError("Shared mappings must be one-to-one and refer to declared canonical roles")
        _validate_shared_mapping(row, roles[canonical_id], native, baseline, reviews, adapter, baseline_adapter)
        mapping[key] = MappingProxyType(row)
        used.add(canonical_id)
    return roles, MappingProxyType(mapping)


def _validate_capture_plan(packet, pins, registry, reviews, adapter):
    """Require a reviewed registry contact for every release-approved capture."""
    if not pins:
        return
    contacts = packet.get("official_sources")
    if not isinstance(contacts, list):
        raise ValueError("Expected an official source list")
    checked = {}
    for index, contact in enumerate(contacts):
        adapter._validate_contact(contact, index)
        key = contact["source_id"]
        if key in checked:
            raise ValueError("Duplicate official source contact")
        checked[key] = contact
    approved = {clause.source_id: clause.source_sha256 for clause in registry.clauses
                if _approved_contact(clause, checked.get(clause.source_id), reviews.get(clause.clause_id), adapter)}
    if any(approved.get(key) != pin for key, pin in pins.items()):
        raise ValueError("Capture plan contains an unreviewed or mismatched source")


def _approved_contact(clause, contact, review, adapter):
    return (
        review is not None and review.spans and clause.provenance_status == "FROZEN_PACKET"
        and review.clause_sha256 == adapter.clause_fingerprint(clause)
        and contact is not None and contact["section"] == review.section and adapter._verified_contact(contact)
        and adapter._contact_matches_clause(contact, clause)
    )


def _shared_clause_ids(admitted, clauses, adapter):
    return {key for key in admitted.keys() & clauses.keys()
            if admitted[key]["clause_sha256"] == adapter.clause_fingerprint(clauses[key])}


def _scoring_authority(bindings, shared, reviews, *, manifest, registry_digests):
    reviewed = {key: {**bindings[key], "review": asdict(reviews[key])} for key in sorted(shared)}
    if manifest is None:
        return dict(schema_version=1, clause_bindings=reviewed), {key: key for key in shared}
    digest, roles, mapping = manifest
    verified = {key: {**mapping[key], **reviewed[key]} for key in sorted(shared & mapping.keys())}
    authority = dict(schema_version=2, manifest_sha256=digest, canonical_roles=roles,
                     verified_shared_mapping=verified, native_registry_sha256=registry_digests)
    return authority, {key: row["canonical_clause_id"] for key, row in verified.items()}


def _evaluate_baseline(data, new_status, clauses, *, bound, shared_ids, blocked, registry, adapter, reviews):
    # Shared authority gates both arms. Preserve the legacy input even when the gate blocks evaluation.
    if blocked:
        return None, "UNSUPPORTED_REQUIRED_EVIDENCE"
    if data is None:
        if bound != shared_ids:
            return None, "UNSHARED_CLAUSE_BINDING"
        return None, "UNSUPPORTED_BASELINE_INPUT" if bound else new_status

    # The original evaluator's snapshot IDs are descriptive. Scope it to the exact shared claims.
    baseline = adapter.tp
    checklists = adapter._reviewed_checklists(registry.checklists, {"shared": clauses}, reviews)
    projected = baseline.Registry(clauses, checklists)
    old = baseline.evaluate(baseline.FactRecord.from_json(data), projected).to_json()
    if any(note.startswith("SOURCE_MISSING:") or note == "CHECKLIST_NOT_REGISTERED" for note in old["qualifiers"]):
        return old, "UNSUPPORTED_REQUIRED_EVIDENCE"
    return old, None


def _paired_row(row, new, shared, baseline_clauses, citation_mapping, adapter, baseline_registry,
                baseline_adapter, reviews):
    bound = set(new["bound_clause_ids"])
    shared_ids = bound & shared
    clauses = [baseline_clauses[key] for key in sorted(shared_ids)]
    data = baseline_input(row, clauses, adapter) if bound and bound == shared_ids else None
    cutoff_blocked = _has_qualifier(new["output"], f"{CUTOFF_WORDING_UNAVAILABLE}:")
    blocked = cutoff_blocked or _has_qualifier(new["output"], "EXACT_REQUIRED_CONTROL_UNAVAILABLE:")
    old, old_reason = _evaluate_baseline(data, new["status"], clauses, bound=bound, shared_ids=shared_ids, blocked=blocked,
                                         registry=baseline_registry, adapter=baseline_adapter, reviews=reviews)
    new_reason = new["status"] if new["status"].startswith("UNSUPPORTED_") else None
    identity = dict(case_id=row["case_id"], input_sha256=new["fact_hash"])
    row_mapping = {key: citation_mapping[key] for key in shared_ids & citation_mapping.keys()}
    receipt = dict(identity, baseline_input=data, baseline_output=old, candidate=new,
                   shared_bound_clause_ids=sorted(shared_ids), unshared_bound_clause_ids=sorted(bound - shared_ids))
    if blocked:
        receipt["baseline_skip_reason"] = "SHARED_EXACT_AUTHORITY_UNAVAILABLE"
    return (dict(identity, output=normalize(old, row_mapping, unsupported=old_reason, cutoff_blocked=cutoff_blocked)),
            dict(identity, output=normalize(new["output"], row_mapping, unsupported=new_reason)), receipt)


def _capture_snapshot(captures, captured):
    for source, content in captures.items() if isinstance(captures, Mapping) else captures:
        captured[source] = content
        yield source, content


def _check_capture_admission(capture_pins, capture_digests, bindings):
    if capture_pins is not None and (
        capture_digests != capture_pins or {binding["source_id"] for binding in bindings.values()} != capture_pins.keys()
    ):
        raise ValueError("Capture bytes or reviewed span admission did not match the release plan")


def _build(raw, expected_sha256, captures, candidate_raw, baseline_raw, adapter,
           baseline_adapter, reviewed_claims, *, expected_split="dev",
           review_manifest=None, expected_manifest_sha256=None, capture_pins=None):
    tp, baseline = adapter.tp, baseline_adapter.tp
    packet, adapter_raw, manifest = _packet_view(raw, expected_sha256, expected_split, review_manifest,
                                                 expected_manifest_sha256, adapter)
    candidate_registry = tp.Registry(*tp._parse_registry(candidate_raw))
    baseline_registry = baseline.Registry(*baseline._parse_registry(baseline_raw))
    baseline_clauses = {clause.clause_id: clause for clause in baseline_registry.clauses}
    reviewed_manifest = None
    if manifest is not None:
        candidate_clauses = {clause.clause_id: clause for clause in candidate_registry.clauses}
        reviewed_manifest = (expected_manifest_sha256, *_reviewed_mapping(
            manifest, candidate_clauses, baseline_clauses, reviewed_claims, adapter, baseline_adapter))
    _validate_capture_plan(packet, capture_pins, candidate_registry, reviewed_claims, adapter)
    captured = {}
    adapter_sha256 = adapter.digest(adapter_raw)
    candidate = adapter.evaluate_packet(adapter_raw, _capture_snapshot(captures, captured), expected_sha256=adapter_sha256,
                                        registry=candidate_registry, reviewed_claims=reviewed_claims)
    capture_digests = {key: adapter.digest(value) for key, value in sorted(captured.items())}
    admitted = candidate["clause_bindings"]
    _check_capture_admission(capture_pins, capture_digests, admitted)
    shared = _shared_clause_ids(admitted, baseline_clauses, baseline_adapter)
    registry_digests = dict(baseline=adapter.digest(baseline_raw), candidate=adapter.digest(candidate_raw))
    authority, citation_mapping = _scoring_authority(admitted, shared, reviewed_claims, manifest=reviewed_manifest,
                                                      registry_digests=registry_digests)
    bindings = dict(schema_version=1, fixture_sha256=adapter.digest(raw),
                    registry_sha256=adapter.digest(canonical(authority)))
    predictions = {name: dict(bindings, rows=[]) for name in ("baseline", "candidate")}
    receipts = []
    for row, new in zip(packet["cases"], candidate["rows"], strict=True):
        old_row, new_row, receipt = _paired_row(row, new, shared, baseline_clauses, citation_mapping, adapter,
                                                baseline_registry, baseline_adapter, reviewed_claims)
        predictions["baseline"]["rows"].append(old_row)
        predictions["candidate"]["rows"].append(new_row)
        receipts.append(receipt)
    receipt = dict(bindings, scoring_authority=authority, candidate_counts=candidate["counts"],
                   reviewed_claims={key: asdict(review) for key, review in reviewed_claims.items()},
                   admitted_clause_bindings=admitted, capture_sha256=capture_digests,
                   native_registry_sha256=registry_digests, rows=receipts)
    if manifest is not None:
        receipt["packet"] = dict(split=expected_split, adapter_packet_sha256=adapter_sha256)
    return predictions, receipt


def _load_verified(source, filename, *, dependencies=None):
    """Execute pinned bytes with a private name and explicit pinned dependencies."""
    with TemporaryDirectory(prefix="transfer-pinned-") as directory:
        name = "_" + Path(directory).name.replace("-", "_")
        module = ModuleType(name)
        module.__file__ = str(Path(directory) / filename)
        if dependencies is not None:
            def import_pinned(dependency, globals=None, locals=None, fromlist=(), level=0):
                if level == 0 and dependency in dependencies:
                    return dependencies[dependency]
                return builtins.__import__(dependency, globals, locals, fromlist, level)
            module.__dict__["__builtins__"] = vars(builtins) | {"__import__": import_pinned}
        sys.modules[name] = module
        try:
            exec(compile(source, module.__file__, "exec"), module.__dict__)
        finally:
            del sys.modules[name]
    return module


def _load_adapters(candidate_source, baseline_source, adapter_source, candidate_evidence):
    evidence = _load_verified(candidate_evidence, EVIDENCE)
    candidate = _load_verified(candidate_source, "typed_policy.py", dependencies={"evidence": evidence})
    baseline = _load_verified(baseline_source, "typed_policy.py")
    return (_load_verified(adapter_source, "dev_adapter.py", dependencies={"typed_policy": candidate}),
            _load_verified(adapter_source, "dev_adapter.py", dependencies={"typed_policy": baseline}))


def _engine_sources():
    sources = {path: git_blob(CANDIDATE, path) for path in ("dev_adapter.py", "typed_policy.py", EVIDENCE, REGISTRY)}
    for path, pinned in sources.items():
        if (ROOT / path).read_bytes() != pinned:
            raise ValueError(f"Candidate file differs from its pin: {path}")
    return sources, git_blob(BASELINE, "typed_policy.py"), git_blob(BASELINE, REGISTRY)


def _engine_pins(material):
    sources, baseline_source, baseline_raw = material

    return dict(pins=dict(baseline=BASELINE, candidate=CANDIDATE),
                native_code_sha256=dict(baseline=sha256(baseline_source).hexdigest(), candidate=sha256(sources["typed_policy.py"]).hexdigest(),
                                        adapter=sha256(sources["dev_adapter.py"]).hexdigest()),
                native_registry_sha256=dict(baseline=sha256(baseline_raw).hexdigest(), candidate=sha256(sources[REGISTRY]).hexdigest()))


def predict(raw, *, expected_sha256, captures, expected_split="dev",
            review_manifest=None, expected_manifest_sha256=None,
            expected_engine_pins=None, capture_pins=None):
    """Run exact local revisions. The prediction API accepts no label data."""
    material = _engine_sources()
    pins = _engine_pins(material)
    if expected_engine_pins is not None and pins != expected_engine_pins:
        raise ValueError("Evaluator or registry release pins do not match")
    sources, baseline_source, baseline_raw = material
    adapter, baseline_adapter = _load_adapters(sources["typed_policy.py"], baseline_source,
                                               sources["dev_adapter.py"], sources[EVIDENCE])
    predictions, receipt = _build(raw, expected_sha256, captures, sources[REGISTRY],
                                  baseline_raw, adapter, baseline_adapter, adapter.REVIEWED_CLAIMS,
                                  expected_split=expected_split, review_manifest=review_manifest,
                                  expected_manifest_sha256=expected_manifest_sha256, capture_pins=capture_pins)
    receipt.update(pins)
    # The exact candidate commit in the existing manifest schema transitively pins this dependency.
    receipt["candidate_dependency_sha256"] = {EVIDENCE: sha256(sources[EVIDENCE]).hexdigest()}
    return predictions, receipt


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("facts", type=Path)
    parser.add_argument("out", type=Path, help="new directory for the paired documents and receipt")
    parser.add_argument("--sha256", required=True, help="independently pinned facts packet digest")
    parser.add_argument("--split", choices=("dev", "holdout"), default="dev")
    parser.add_argument("--review-manifest", type=Path)
    parser.add_argument("--review-manifest-sha256", help="independently pinned reviewer manifest digest")
    parser.add_argument("--capture", action="append", default=[], metavar="SOURCE_ID=PATH")
    args = parser.parse_args(argv)
    paths = {}
    for binding in args.capture:
        source, separator, path = binding.partition("=")
        if not separator or not source or not path or source in paths:
            parser.error("expected unique SOURCE_ID=PATH capture assignments")
        paths[source] = Path(path)
    captures = ((source, path.read_bytes()) for source, path in paths.items())
    try:
        manifest = args.review_manifest.read_bytes() if args.review_manifest is not None else None
        predictions, receipt = predict(args.facts.read_bytes(), expected_sha256=args.sha256, captures=captures,
                                       expected_split=args.split, review_manifest=manifest,
                                       expected_manifest_sha256=args.review_manifest_sha256)
        args.out.mkdir()
        for name, payload in dict(predictions, receipt=receipt).items():
            (args.out / f"{name}.json").write_bytes(canonical(payload) + b"\n")
    except (ValueError, OSError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
