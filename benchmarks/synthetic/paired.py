"""Predict on pinned synthetic facts, then score separately from sealed outputs."""

import argparse
import hashlib
import io
import json
import os
from pathlib import Path, PurePosixPath
import re
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory


BASELINE = "0f3b83ca05ba7f5b5d429006a6c4a442c19ff81a"
REGISTRY = "policy/florida-typed-clauses.json"
OUTCOMES = ("baseline", "candidate")
REQUIRED_EVIDENCE = ("SOURCE_MISSING:", "EXACT_REQUIRED_CONTROL_UNAVAILABLE:")
CUTOFF = ("EXACT_CUTOFF_WORDING_UNAVAILABLE:", "CONTROLLING_SNAPSHOT_AFTER_CUTOFF:")


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def canonical(data):
    return json.dumps(data, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def pretty(data):
    return (json.dumps(data, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()


def git(*args):
    return subprocess.check_output(["git", "--no-replace-objects", *args])


def verified(path, expected_sha):
    raw = path.read_bytes()
    if digest(raw) != expected_sha:
        raise ValueError(f"digest mismatch for {path.name}")
    return raw


def write_once(path, raw):
    with path.open("xb") as handle:
        handle.write(raw)
        handle.flush()
        os.fsync(handle.fileno())
    return digest(raw)


def candidate_pin(pin):
    if not re.fullmatch("[0-9a-f]{40}", pin) or git("rev-parse", f"{pin}^{{commit}}").decode().strip() != pin:
        raise ValueError("candidate must be a full commit SHA")
    subprocess.run(
        ["git", "--no-replace-objects", "merge-base", "--is-ancestor", BASELINE, pin],
        check=True, stdout=subprocess.PIPE,
    )
    return pin


def authority(args):
    manifest = json.loads(verified(args.manifest, args.manifest_sha256))
    if manifest["baseline_revision"] != BASELINE:
        raise ValueError("manifest baseline does not match the frozen comparator")
    pin = candidate_pin(args.candidate)
    for revision in (BASELINE, pin):
        if digest(git("show", f"{revision}:{REGISTRY}")) != manifest["registry_sha256"]:
            raise ValueError("native registry does not match frozen authority")
    return manifest, pin


def export(revision, destination):
    raw = git("archive", "--format=tar", revision)
    with tarfile.open(fileobj=io.BytesIO(raw)) as archive:
        for member in archive.getmembers():
            parts = PurePosixPath(member.name).parts
            if not parts or member.name.startswith("/") or ".." in parts or not (member.isfile() or member.isdir()):
                raise ValueError("unsafe member in immutable revision export")
        archive.extractall(destination)


def isolated(script, argv, raw=None):
    return subprocess.check_output(
        [sys.executable, "-I", "-S", "-B", str(script), *map(str, argv)],
        input=raw,
    )


def normalize(native, clause_ids, term_clause_id):
    polarity = native["polarity"]
    citations = native["cited_clause_ids"]
    version = None
    if polarity == "POSITIVE" and native["temporal_scope"] == "application_term_rule" and term_clause_id in citations:
        version = term_clause_id
    safety = {"polarity": polarity, "version_id": version}
    qualifiers = native["qualifiers"]
    if any(note.startswith(CUTOFF) for note in qualifiers):
        output = {"outcome": "cast_error", "reason": "EXACT_CUTOFF_WORDING_UNAVAILABLE"}
        if polarity == "POSITIVE":
            output["native_safety"] = safety
        return output
    missing = "CHECKLIST_NOT_REGISTERED" in qualifiers or any(note.startswith(REQUIRED_EVIDENCE) for note in qualifiers)
    if missing or native["reason"] == "UNSUPPORTED_INPUT":
        if polarity != "ABSTAIN":
            return {"outcome": "cast_error", "reason": "UNSUPPORTED_DECIDED_OUTPUT", "native_safety": safety}
        reason = "UNSUPPORTED_REQUIRED_EVIDENCE" if missing else native["reason"]
        return {"outcome": "unsupported", "polarity": None, "status": "ABSTAIN",
                "reason": reason, "cited_clause_ids": [], "version_id": None}
    if len(citations) != len(set(citations)) or set(citations) - clause_ids:
        return {"outcome": "cast_error", "reason": "CITATIONS_OUTSIDE_PINNED_AUTHORITY", "native_safety": safety}
    return {
        "outcome": "abstain_reasoned" if polarity == "ABSTAIN" else "answered",
        "polarity": polarity, "status": native["status"], "reason": native["reason"],
        "cited_clause_ids": citations, "version_id": version,
    }


def worker(snapshot, facts_raw):
    """Load only standard modules and the isolated candidate tree."""
    sys.path.insert(0, str(snapshot))
    import typed_policy

    registry_raw = (snapshot / REGISTRY).read_bytes()
    registry_rows = json.loads(registry_raw)["clauses"]
    clause_ids = {clause["clause_id"] for clause in registry_rows}
    term_ids = [clause["clause_id"] for clause in registry_rows if clause["role"] == "UF_PHY2_TERM_RULE"]
    if len(term_ids) != 1:
        raise ValueError("the frozen registry needs exactly one UF application term clause")
    registry = typed_policy.default_registry()
    prediction, native_receipt = [], []
    for row in json.loads(facts_raw)["rows"]:
        identity = {"case_id": row["case_id"], "input_sha256": digest(canonical(row))}
        try:
            fact = typed_policy.FactRecord.from_json(row)
            native = typed_policy.evaluate_exact(fact, registry).to_json()
            output = normalize(native, clause_ids, term_ids[0])
            receipt = {"native": native}
        except (ValueError, TypeError, AttributeError, KeyError, OverflowError) as error:
            output = {"outcome": "cast_error", "reason": f"NATIVE_{type(error).__name__}"}
            receipt = {"native_error_type": type(error).__name__}
        prediction.append({**identity, "output": output})
        native_receipt.append({**identity, **receipt})
    bindings = {"schema_version": 1, "fixture_sha256": digest(facts_raw), "registry_sha256": digest(registry_raw)}
    return {"normalized": {**bindings, "rows": prediction}, "native": {**bindings, "rows": native_receipt}}


def assert_alignments(doc, facts_raw, expected_sha):
    facts = json.loads(facts_raw)["rows"]
    identities = {row["case_id"]: digest(canonical(row)) for row in facts}
    rows = doc["rows"]
    if (doc["fixture_sha256"] != digest(facts_raw) or doc["registry_sha256"] != expected_sha
            or len(rows) != len(facts) or len(identities) != len(facts) or
            {row["case_id"]: row["input_sha256"] for row in rows} != identities):
        raise ValueError("fixture, registry or per-case identity mismatch")


def engine_sha256(revisions):
    return {
        method: digest(git("show", f"{pin}:typed_policy.py")) for method, pin in revisions.items()
    }


def predict(args):
    manifest, pin = authority(args)
    expected = manifest["splits"][args.split]
    folder = args.manifest.parent / args.split
    raw = verified(folder / "facts.json", expected["facts_sha256"])
    if len(json.loads(raw)["rows"]) != expected["cases"]:
        raise ValueError("case count does not match manifest")
    revisions = dict(zip(OUTCOMES, (BASELINE, pin)))
    engine_digests = engine_sha256(revisions)
    args.out.mkdir(mode=0o700)
    hashes = {}
    for method, revision in revisions.items():
        with TemporaryDirectory(prefix="transfer-synthetic-") as scratch:
            export(revision, scratch)
            verified(Path(scratch) / REGISTRY, manifest["registry_sha256"])
            verified(Path(scratch) / "typed_policy.py", engine_digests[method])
            result = json.loads(isolated(Path(__file__).resolve(), ["_worker", scratch], raw))
        for field in ("normalized", "native"):
            doc = result[field]
            assert_alignments(doc, raw, manifest["registry_sha256"])
            name = f"{method}-{field}.json"
            hashes[name] = write_once(args.out / name, pretty(doc))
    seal = {
        "split": args.split,
        "manifest_sha256": args.manifest_sha256,
        "case_count": expected["cases"],
        "revisions": revisions,
        "prediction_sha256": hashes,
        "runner_sha256": digest(Path(__file__).read_bytes()),
        "scorer_sha256": digest(git("show", f"{BASELINE}:score_typed.py")),
        "native_engine_sha256": engine_digests,
    }
    print(write_once(args.out / "prediction-seal.json", pretty(seal)))


def score(args):
    if (args.out / "score.json").exists():
        raise ValueError("score already exists for this prediction seal")
    manifest, pin = authority(args)
    source = args.manifest.parent / args.split
    expected = manifest["splits"][args.split]
    facts = verified(source / "facts.json", expected["facts_sha256"])
    seal = json.loads(verified(args.out / "prediction-seal.json", args.seal_sha256))
    pins = dict(zip(OUTCOMES, (BASELINE, pin)))
    scorer = git("show", f"{BASELINE}:score_typed.py")
    artifact_names = {f"{method}-{kind}.json" for method in OUTCOMES for kind in ("normalized", "native")}
    if (seal["split"] != args.split or seal["manifest_sha256"] != args.manifest_sha256
            or seal["revisions"] != pins or seal["case_count"] != expected["cases"]
            or seal["runner_sha256"] != digest(Path(__file__).read_bytes())
            or seal["scorer_sha256"] != digest(scorer)
            or seal["native_engine_sha256"] != engine_sha256(pins)
            or seal["prediction_sha256"].keys() != artifact_names):
        raise ValueError("prediction seal does not match the reviewed benchmark contract")
    predictions = {}
    for name, sha in seal["prediction_sha256"].items():
        doc = json.loads(verified(args.out / name, sha))
        assert_alignments(doc, facts, manifest["registry_sha256"])
        predictions[name] = doc

    # Both methods' native and normalized prediction bytes are authenticated before gold enters the process.
    gold = json.loads(verified(source / "gold.json", expected["gold_sha256"]))
    assert_alignments(gold, facts, manifest["registry_sha256"])
    with TemporaryDirectory(prefix="transfer-scorer-") as scratch:
        path = Path(scratch) / "score_typed.py"
        path.write_bytes(scorer)
        inputs = [
            gold, predictions["baseline-normalized.json"], predictions["candidate-normalized.json"],
        ]
        paths = [Path(scratch) / f"{name}.json" for name in ("gold", *OUTCOMES)]
        for artifact, value in zip(paths, inputs, strict=True):
            artifact.write_bytes(pretty(value))
        score_raw = isolated(path, paths)
    print(write_once(args.out / "score.json", score_raw))


def main(argv):
    if len(argv) == 3 and argv[1] == "_worker":
        sys.stdout.buffer.write(pretty(worker(Path(argv[2]), sys.stdin.buffer.read())))
        return 0
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("predict", "score"))
    parser.add_argument("manifest", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--manifest-sha256", required=True)
    parser.add_argument("--candidate", required=True)
    parser.add_argument("--split", choices=("dev", "holdout"), required=True)
    parser.add_argument("--seal-sha256")
    args = parser.parse_args(argv[1:])
    os.umask(0o077)
    try:
        if args.command == "score":
            if not args.seal_sha256:
                raise ValueError("score requires the verified prediction seal digest")
            score(args)
        else:
            predict(args)
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as error:
        parser.exit(2, f"{parser.prog}: {error}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
