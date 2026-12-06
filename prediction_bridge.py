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
CANDIDATE = "fe116ab5a6ec6f2ae598764c22018405b037d18c"
REGISTRY = "policy/florida-typed-clauses.json"
EVIDENCE = "evidence.py"
IRSC_AS = "IRSC-DC-LEGAL-AS-NONE-CURRENTLY"


def git_blob(revision, path):
    return subprocess.run(["git", "--no-replace-objects", "show", f"{revision}:{path}"], cwd=ROOT,
                          check=True, stdout=subprocess.PIPE).stdout


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":")).encode("utf-8")


CUTOFF_WORDING_UNAVAILABLE = "EXACT_CUTOFF_WORDING_UNAVAILABLE"


def normalize(native, shared, *, unsupported=None, cutoff_blocked=False):
    version_id = None  # Neither pinned native output names an audited selected version.
    qualifiers = native.get("qualifiers", ()) if native is not None else ()
    if cutoff_blocked or any(note.startswith(("CONTROLLING_SNAPSHOT_AFTER_CUTOFF:",
                                               f"{CUTOFF_WORDING_UNAVAILABLE}:")) for note in qualifiers):
        output = dict(outcome="cast_error", reason=CUTOFF_WORDING_UNAVAILABLE)
        if native is not None and native["polarity"] == "POSITIVE":
            # A failed cast cannot earn decision credit, but an executed affirmative is a safety signal.
            output["native_safety"] = dict(polarity="POSITIVE", version_id=version_id)
        return output
    if native is not None:
        safety = dict(polarity=native["polarity"], version_id=version_id)
        citations = native["cited_clause_ids"]
        if len(citations) != len(set(citations)) or set(citations).difference(shared):
            return dict(outcome="cast_error", reason="CITATIONS_OUTSIDE_AUDITED_NAMESPACE", native_safety=safety)
        if unsupported and safety["polarity"] != "ABSTAIN":
            return dict(outcome="cast_error", reason="UNSUPPORTED_DECIDED_OUTPUT", native_safety=safety)
    if unsupported or (native is not None and native["polarity"] == "ABSTAIN"
                       and native["reason"] == "UNSUPPORTED_INPUT"):
        return dict(outcome="unsupported", polarity=None, status="ABSTAIN",
                    reason=unsupported or native["reason"], cited_clause_ids=[], version_id=version_id)
    if native is None:
        return dict(outcome="cast_error", reason="NATIVE_RESULT_UNAVAILABLE")
    reason = native["reason"]
    outcome = "answered"
    if native["polarity"] == "ABSTAIN":
        outcome = "abstain_reasoned"
    return dict(outcome=outcome, polarity=native["polarity"], status=native["status"],
                reason=reason, cited_clause_ids=[shared[key] for key in citations], version_id=version_id)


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


def _packet_view(raw, expected_sha256, expected_split, manifest_raw, manifest_sha256, adapter):
    if adapter.digest(raw) != expected_sha256:
        raise ValueError("Facts packet does not match its release digest")
    if expected_split not in ("dev", "holdout"):
        raise ValueError("Expected a dev or holdout split")
    if (manifest_raw is None) != (manifest_sha256 is None) or (expected_split == "holdout" and manifest_raw is None):
        raise ValueError("Supply a reviewer manifest and its independent digest")
    packet = adapter.tp._strict(raw.decode("utf-8"))
    if not isinstance(packet, dict) or packet.get("split") != expected_split:
        raise ValueError("Facts packet split does not match the expected split")
    manifest = None
    if manifest_raw is not None:
        if adapter.digest(manifest_raw) != manifest_sha256:
            raise ValueError("Reviewer manifest does not match its release digest")
        manifest = adapter.tp._strict(manifest_raw.decode("utf-8"))
        adapter.tp._exact_keys(manifest, ("schema_version", "split", "packet_sha256",
                                        "canonical_roles", "shared_mappings"), "reviewer manifest")
        if (type(manifest["schema_version"]) is not int or manifest["schema_version"] != 1
                or manifest["split"] != expected_split or manifest["packet_sha256"] != expected_sha256):
            raise ValueError("Reviewer manifest does not bind the expected split and facts digest")
    if expected_split == "dev":
        return packet, raw, manifest
    cases = packet.get("cases")
    if not isinstance(cases, list) or any(not isinstance(row, dict) or row.get("split") != expected_split
                                          for row in cases):
        raise ValueError("Every case must have the expected split")
    view = dict(packet, split="dev", cases=[dict(row, split="dev") for row in cases])
    return packet, canonical(view), manifest


def _reviewed_mapping(manifest, native, baseline, reviews, adapter, baseline_adapter):
    if not isinstance(manifest["canonical_roles"], list) or not isinstance(manifest["shared_mappings"], list):
        raise ValueError("Reviewer manifest roles and mappings must be arrays")
    roles = {}
    for row in manifest["canonical_roles"]:
        adapter.tp._exact_keys(row, ("canonical_clause_id", "scope", "subject", "role"), "canonical role")
        if any(not isinstance(value, str) or not value or value.strip() != value for value in row.values()):
            raise ValueError("Canonical role fields must be nonempty strings")
        key = row["canonical_clause_id"]
        if key in roles:
            raise ValueError("Duplicate canonical role ID")
        for clause in (native.get(key), baseline.get(key)):
            if clause is not None and (clause.scope.name, clause.subject, clause.role) != (
                row["scope"], row["subject"], row["role"]
            ):
                raise ValueError("Canonical role cannot redefine a native clause ID")
        roles[key] = row
    mapping = {}
    used = set()
    for row in manifest["shared_mappings"]:
        adapter.tp._exact_keys(row, ("native_clause_id", "canonical_clause_id", "clause_sha256",
                                    "review_sha256"), "shared clause mapping")
        if any(not isinstance(value, str) or not value or value.strip() != value for value in row.values()):
            raise ValueError("Shared mapping fields must be nonempty strings")
        key, canonical_id = row["native_clause_id"], row["canonical_clause_id"]
        if key in mapping or canonical_id in used or canonical_id not in roles:
            raise ValueError("Shared mappings must be one-to-one and refer to declared canonical roles")
        clause, other, review = native.get(key), baseline.get(key), reviews.get(key)
        role = roles[canonical_id]
        if clause is None or other is None or review is None or (
            (clause.scope.name, clause.subject, clause.role) != (role["scope"], role["subject"], role["role"])
            or row["clause_sha256"] != review.clause_sha256
            or row["clause_sha256"] != adapter.clause_fingerprint(clause)
            or row["clause_sha256"] != baseline_adapter.clause_fingerprint(other)
            or row["review_sha256"] != adapter.digest(canonical(asdict(review)))
        ):
            raise ValueError("Shared mapping does not match the exact reviewed native clause and role")
        if canonical_id != key:
            if (key == IRSC_AS or canonical_id in native or canonical_id in baseline
                    or len(review.spans) != 1
                    or clause.role in {"ALUMNI_AA", "PROPOSAL", "COMMITTEE_RECOMMENDATION", "RESCISSION"}):
                raise ValueError("Alias requires one controlling reviewed span and cannot replace a native identity")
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
    approved = {}
    for clause in registry.clauses:
        review = reviews.get(clause.clause_id)
        if (review is None or not review.spans or clause.provenance_status != "FROZEN_PACKET"
                or review.clause_sha256 != adapter.clause_fingerprint(clause)):
            continue
        key = clause.source_id
        item = checked.get(key)
        if item is not None and (
            item["url"], item["sha256"], item["section"], item["publication_date"],
            item["last_modified_date"], item["source_observed_date"], item["source_origin"],
            item["is_official_source"], item["http_status"],
        ) == (
            clause.source_url, clause.source_sha256, review.section, adapter._iso(clause.publication_date),
            adapter._iso(clause.last_modified_date), adapter._iso(clause.source_observed_date),
            "official_verified", True, 200,
        ):
            approved[key] = clause.source_sha256
    if any(approved.get(key) != pin for key, pin in pins.items()):
        raise ValueError("Capture plan contains an unreviewed or mismatched source")


def _build(raw, expected_sha256, captures, candidate_raw, baseline_raw, adapter,
           baseline_adapter, reviewed_claims, *, expected_split="dev",
           review_manifest=None, expected_manifest_sha256=None, capture_pins=None):
    tp = adapter.tp
    baseline = baseline_adapter.tp
    packet, adapter_raw, manifest = _packet_view(raw, expected_sha256, expected_split, review_manifest,
                                                 expected_manifest_sha256, adapter)
    candidate_registry = tp.Registry(*tp._parse_registry(candidate_raw))
    baseline_registry = baseline.Registry(*baseline._parse_registry(baseline_raw))
    baseline_clauses = {clause.clause_id: clause for clause in baseline_registry.clauses}
    if manifest is not None:
        candidate_clauses = {clause.clause_id: clause for clause in candidate_registry.clauses}
        roles, mapping = _reviewed_mapping(manifest, candidate_clauses, baseline_clauses,
                                          reviewed_claims, adapter, baseline_adapter)
    if capture_pins is not None:
        _validate_capture_plan(packet, capture_pins, candidate_registry, reviewed_claims, adapter)
    captured = {}

    def capture_snapshot():
        for source, content in captures.items() if isinstance(captures, Mapping) else captures:
            captured[source] = content
            yield source, content

    adapter_sha256 = adapter.digest(adapter_raw)
    candidate = adapter.evaluate_packet(adapter_raw, capture_snapshot(), expected_sha256=adapter_sha256,
                                        registry=candidate_registry, reviewed_claims=reviewed_claims)
    capture_digests = {key: adapter.digest(value) for key, value in sorted(captured.items())}
    if capture_pins is not None and (
        capture_digests != capture_pins or
        {binding["source_id"] for binding in candidate["clause_bindings"].values()} != capture_pins.keys()
    ):
        raise ValueError("Capture bytes or reviewed span admission did not match the release plan")
    shared = {key for key, binding in candidate["clause_bindings"].items()
              if key in baseline_clauses
              and binding["clause_sha256"] == baseline_adapter.clause_fingerprint(baseline_clauses[key])}
    authority = {"schema_version": 1, "clause_bindings": {
        key: {**candidate["clause_bindings"][key], "review": asdict(reviewed_claims[key])}
        for key in sorted(shared)}}
    citation_mapping = {key: key for key in shared}
    if manifest is not None:
        verified = {key: {**mapping[key], **authority["clause_bindings"][key]} for key in sorted(shared & mapping.keys())}
        authority = dict(schema_version=2, manifest_sha256=expected_manifest_sha256,
                         canonical_roles=roles, verified_shared_mapping=verified,
                         native_registry_sha256=dict(baseline=adapter.digest(baseline_raw),
                                                     candidate=adapter.digest(candidate_raw)))
        citation_mapping = {key: row["canonical_clause_id"] for key, row in verified.items()}
    bindings = dict(schema_version=1, fixture_sha256=adapter.digest(raw),
                    registry_sha256=adapter.digest(canonical(authority)))
    predictions = {name: dict(bindings, rows=[]) for name in ("baseline", "candidate")}
    receipts = []
    for row, new in zip(packet["cases"], candidate["rows"], strict=True):
        bound = set(new["bound_clause_ids"])
        shared_ids = bound & shared
        clauses = [baseline_clauses[key] for key in sorted(shared_ids)]
        data = baseline_input(row, clauses, adapter) if bound and bound == shared_ids else None
        qualifiers = (new["output"] or {}).get("qualifiers", ())
        cutoff_blocked = any(note.startswith(f"{CUTOFF_WORDING_UNAVAILABLE}:") for note in qualifiers)
        shared_authority_unavailable = cutoff_blocked or any(
            note.startswith("EXACT_REQUIRED_CONTROL_UNAVAILABLE:") for note in qualifiers)
        old = None
        old_reason = None
        # Evidence qualification applies to both arms before the legacy evaluator sees the
        # shared projection. Preserve its input without invoking it on a blocked case.
        if shared_authority_unavailable:
            old_reason = "UNSUPPORTED_REQUIRED_EVIDENCE"
        elif data is None:
            old_reason = ("UNSHARED_CLAUSE_BINDING" if bound != shared_ids else
                          "UNSUPPORTED_BASELINE_INPUT" if bound else new["status"])
        else:
            # The original evaluator's snapshot IDs are descriptive. Give it only
            # the exact reviewed clauses so it cannot pick up unreviewed sources.
            checklists = baseline_adapter._reviewed_checklists(
                baseline_registry.checklists, {"shared": clauses}, reviewed_claims)
            projected_registry = baseline.Registry(clauses, checklists)
            old = baseline.evaluate(baseline.FactRecord.from_json(data), projected_registry).to_json()
            if any(note.startswith("SOURCE_MISSING:") or note == "CHECKLIST_NOT_REGISTERED"
                   for note in old["qualifiers"]):
                old_reason = "UNSUPPORTED_REQUIRED_EVIDENCE"
        new_reason = new["status"] if new["status"].startswith("UNSUPPORTED_") else None
        identity = dict(case_id=row["case_id"], input_sha256=new["fact_hash"])
        row_mapping = {key: citation_mapping[key] for key in shared_ids & citation_mapping.keys()}
        predictions["baseline"]["rows"].append(dict(identity, output=normalize(
            old, row_mapping, unsupported=old_reason, cutoff_blocked=cutoff_blocked)))
        predictions["candidate"]["rows"].append(dict(identity, output=normalize(
            new["output"], row_mapping, unsupported=new_reason)))
        receipt_row = dict(identity, baseline_input=data, baseline_output=old, candidate=new,
                           shared_bound_clause_ids=sorted(shared_ids),
                           unshared_bound_clause_ids=sorted(bound - shared_ids))
        if shared_authority_unavailable:
            receipt_row["baseline_skip_reason"] = "SHARED_EXACT_AUTHORITY_UNAVAILABLE"
        receipts.append(receipt_row)
    receipt = dict(bindings, scoring_authority=authority, candidate_counts=candidate["counts"],
                   reviewed_claims={key: asdict(review) for key, review in reviewed_claims.items()},
                   admitted_clause_bindings=candidate["clause_bindings"],
                   capture_sha256=capture_digests,
                   native_registry_sha256=dict(baseline=adapter.digest(baseline_raw),
                                               candidate=adapter.digest(candidate_raw)),
                   rows=receipts)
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

    def digest(raw):
        return sha256(raw).hexdigest()
    return dict(pins=dict(baseline=BASELINE, candidate=CANDIDATE),
                native_code_sha256=dict(baseline=digest(baseline_source), candidate=digest(sources["typed_policy.py"]),
                                        adapter=digest(sources["dev_adapter.py"])),
                native_registry_sha256=dict(baseline=digest(baseline_raw), candidate=digest(sources[REGISTRY])))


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
