"""Build paired score_typed inputs and a native receipt from a pinned facts-only packet."""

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
from types import ModuleType


ROOT = Path(__file__).resolve().parent
BASELINE = "e1bd7bcdcebb1aefa00976331f3867d2f99f4b87"
CANDIDATE = "756e7f00bcfc8151fe68ed6b379dcc52a26fe689"
REGISTRY = "policy/florida-typed-clauses.json"


def git_blob(revision, path):
    return subprocess.run(["git", "show", f"{revision}:{path}"], cwd=ROOT,
                          check=True, stdout=subprocess.PIPE).stdout


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":")).encode("utf-8")


def normalize(native, shared, *, unsupported=None):
    version_id = None  # Neither pinned native output names an audited selected version.
    if native is not None:
        safety = dict(polarity=native["polarity"], version_id=version_id)
        citations = native["cited_clause_ids"]
        if len(citations) != len(set(citations)) or set(citations) - shared:
            return dict(outcome="cast_error", reason="CITATIONS_OUTSIDE_AUDITED_NAMESPACE", native_safety=safety)
        if unsupported and safety["polarity"] != "ABSTAIN":
            return dict(outcome="cast_error", reason="UNSUPPORTED_DECIDED_OUTPUT", native_safety=safety)
    if unsupported:
        return dict(outcome="unsupported", polarity="ABSTAIN", status="ABSTAIN",
                    reason=unsupported, cited_clause_ids=[], version_id=version_id)
    if native is None:
        return dict(outcome="cast_error", reason="NATIVE_RESULT_UNAVAILABLE")
    reason = native["reason"]
    outcome = "answered"
    if native["polarity"] == "ABSTAIN":
        outcome = "unsupported" if reason == "UNSUPPORTED_INPUT" else "abstain_reasoned"
    return dict(outcome=outcome, polarity=native["polarity"], status=native["status"],
                reason=reason, cited_clause_ids=citations, version_id=version_id)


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


def _build(raw, expected_sha256, captures, candidate_raw, baseline_raw, adapter,
           baseline_adapter, reviewed_claims):
    tp = adapter.tp
    baseline = baseline_adapter.tp
    candidate_registry = tp.Registry(*tp._parse_registry(candidate_raw))
    baseline_registry = baseline.Registry(*baseline._parse_registry(baseline_raw))
    captured = {}

    def capture_snapshot():
        for source, content in captures.items() if isinstance(captures, Mapping) else captures:
            captured[source] = content
            yield source, content

    candidate = adapter.evaluate_packet(raw, capture_snapshot(), expected_sha256=expected_sha256,
                                        registry=candidate_registry, reviewed_claims=reviewed_claims)
    baseline_clauses = {clause.clause_id: clause for clause in baseline_registry.clauses}
    shared = {key for key, binding in candidate["clause_bindings"].items()
              if key in baseline_clauses
              and binding["clause_sha256"] == baseline_adapter.clause_fingerprint(baseline_clauses[key])}
    authority = {"schema_version": 1, "clause_bindings": {
        key: {**candidate["clause_bindings"][key], "review": asdict(reviewed_claims[key])}
        for key in sorted(shared)}}
    bindings = dict(schema_version=1, fixture_sha256=adapter.digest(raw),
                    registry_sha256=adapter.digest(canonical(authority)))
    predictions = {name: dict(bindings, rows=[]) for name in ("baseline", "candidate")}
    receipts = []
    for row, new in zip(json.loads(raw)["cases"], candidate["rows"], strict=True):
        bound = set(new["bound_clause_ids"])
        shared_ids = bound & shared
        clauses = [baseline_clauses[key] for key in sorted(shared_ids)]
        data = baseline_input(row, clauses, adapter) if bound and bound == shared_ids else None
        old = None
        if data is not None:
            # The original evaluator's snapshot IDs are descriptive. Give it only
            # the exact reviewed clauses so it cannot pick up unreviewed sources.
            checklists = baseline_adapter._reviewed_checklists(
                baseline_registry.checklists, {"shared": clauses}, reviewed_claims)
            projected_registry = baseline.Registry(clauses, checklists)
            old = baseline.evaluate(baseline.FactRecord.from_json(data), projected_registry).to_json()
        old_reason = None
        if data is None:
            old_reason = ("UNSHARED_CLAUSE_BINDING" if bound != shared_ids else
                          "UNSUPPORTED_BASELINE_INPUT" if bound else new["status"])
        elif any(note.startswith("SOURCE_MISSING:") or note == "CHECKLIST_NOT_REGISTERED"
                 for note in old["qualifiers"]):
            old_reason = "UNSUPPORTED_REQUIRED_EVIDENCE"
        new_reason = new["status"] if new["status"].startswith("UNSUPPORTED_") else None
        identity = dict(case_id=row["case_id"], input_sha256=new["fact_hash"])
        for name, native, reason in (("baseline", old, old_reason), ("candidate", new["output"], new_reason)):
            predictions[name]["rows"].append(dict(identity, output=normalize(native, shared_ids, unsupported=reason)))
        receipts.append(dict(identity, baseline_input=data, baseline_output=old, candidate=new,
                             shared_bound_clause_ids=sorted(shared_ids),
                             unshared_bound_clause_ids=sorted(bound - shared_ids)))
    receipt = dict(bindings, scoring_authority=authority, candidate_counts=candidate["counts"],
                   reviewed_claims={key: asdict(review) for key, review in reviewed_claims.items()},
                   admitted_clause_bindings=candidate["clause_bindings"],
                   capture_sha256={key: adapter.digest(value) for key, value in sorted(captured.items())},
                   native_registry_sha256=dict(baseline=adapter.digest(baseline_raw),
                                               candidate=adapter.digest(candidate_raw)),
                   rows=receipts)
    return predictions, receipt


def _load_verified(source, filename, *, policy=None):
    """Execute pinned bytes with a private name and explicit adapter dependency."""
    with TemporaryDirectory(prefix="transfer-pinned-") as directory:
        name = "_" + Path(directory).name.replace("-", "_")
        module = ModuleType(name)
        module.__file__ = str(Path(directory) / filename)
        if policy is not None:
            def import_pinned(dependency, globals=None, locals=None, fromlist=(), level=0):
                if dependency == "typed_policy" and level == 0:
                    return policy
                return builtins.__import__(dependency, globals, locals, fromlist, level)
            module.__dict__["__builtins__"] = vars(builtins) | {"__import__": import_pinned}
        sys.modules[name] = module
        try:
            exec(compile(source, module.__file__, "exec"), module.__dict__)
        finally:
            del sys.modules[name]
    return module


def _load_adapters(candidate_source, baseline_source, adapter_source):
    candidate = _load_verified(candidate_source, "typed_policy.py")
    baseline = _load_verified(baseline_source, "typed_policy.py")
    return (_load_verified(adapter_source, "dev_adapter.py", policy=candidate),
            _load_verified(adapter_source, "dev_adapter.py", policy=baseline))


def predict(raw, *, expected_sha256, captures):
    """Run exact local revisions. The prediction API accepts no label data."""
    sources = {path: git_blob(CANDIDATE, path) for path in ("dev_adapter.py", "typed_policy.py", REGISTRY)}
    for path, pinned in sources.items():
        if (ROOT / path).read_bytes() != pinned:
            raise ValueError(f"Candidate file differs from its pin: {path}")
    baseline_source = git_blob(BASELINE, "typed_policy.py")
    baseline_raw = git_blob(BASELINE, REGISTRY)
    adapter, baseline_adapter = _load_adapters(sources["typed_policy.py"], baseline_source,
                                               sources["dev_adapter.py"])
    predictions, receipt = _build(raw, expected_sha256, captures, sources[REGISTRY],
                                  baseline_raw, adapter, baseline_adapter, adapter.REVIEWED_CLAIMS)
    receipt["pins"] = dict(baseline=BASELINE, candidate=CANDIDATE)
    receipt["native_code_sha256"] = dict(baseline=sha256(baseline_source).hexdigest(),
                                        candidate=sha256(sources["typed_policy.py"]).hexdigest(),
                                        adapter=sha256(sources["dev_adapter.py"]).hexdigest())
    return predictions, receipt


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("facts", type=Path)
    parser.add_argument("out", type=Path, help="new directory for the paired documents and receipt")
    parser.add_argument("--sha256", required=True, help="independently pinned facts packet digest")
    parser.add_argument("--capture", action="append", default=[], metavar="SOURCE_ID=PATH")
    args = parser.parse_args(argv)
    paths = {}
    for binding in args.capture:
        source, separator, path = binding.partition("=")
        if not separator or not source or not path or source in paths:
            parser.error("expected unique SOURCE_ID=PATH capture assignments")
        paths[source] = Path(path)
    captures = ((source, path.read_bytes()) for source, path in paths.items())
    predictions, receipt = predict(args.facts.read_bytes(), expected_sha256=args.sha256, captures=captures)
    args.out.mkdir()
    for name, payload in dict(predictions, receipt=receipt).items():
        (args.out / f"{name}.json").write_bytes(canonical(payload) + b"\n")


if __name__ == "__main__":
    main()
