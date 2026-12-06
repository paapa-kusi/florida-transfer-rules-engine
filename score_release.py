"""Seal pinned fact-only predictions, then verify and score the pinned gold."""

import argparse
from contextlib import ExitStack
from hashlib import sha256
import json
import os
from pathlib import Path, PurePosixPath
import re
import signal
import stat
import sys
from tempfile import TemporaryDirectory
from types import ModuleType
import unicodedata


ROOT = Path(__file__).resolve().parent
MANIFEST_KEYS = ("schema_version", "split", "facts", "cases", "review_manifest", "captures",
                 "engine_pins", "bridge_sha256", "scorer_sha256", "authority_sha256", "gold")


def digest(raw):
    return sha256(raw).hexdigest()


def _json(raw):
    def unique(pairs):
        value = {}
        for key, item in pairs:
            if key in value:
                raise ValueError(f"Duplicate JSON key: {key}")
            value[key] = item
        return value

    def invalid(token):
        raise ValueError(f"Non-finite JSON number: {token}")

    return json.loads(raw.decode("utf-8"), object_pairs_hook=unique, parse_constant=invalid)


def _keys(value, expected, name):
    if not isinstance(value, dict) or value.keys() != set(expected):
        raise ValueError(f"Unexpected fields in {name}")


def _pin(value):
    if not isinstance(value, str) or re.fullmatch(r"[0-9a-f]{64}", value) is None:
        raise ValueError("Expected an independently pinned lowercase SHA-256")


def _id(value):
    if not isinstance(value, str) or not value or value.strip() != value:
        raise ValueError("Expected a nonempty release identifier")


def _path(value):
    _id(value)
    path = PurePosixPath(value)
    if ("\x00" in value or value != path.as_posix() or path.is_absolute()
            or ".." in path.parts or not path.parts):
        raise ValueError("Release paths must be canonical relative file paths")
    return path


def _validate_manifest(manifest, manifest_name):
    _keys(manifest, MANIFEST_KEYS, "release manifest")
    if type(manifest["schema_version"]) is not int or manifest["schema_version"] != 1:
        raise ValueError("Expected release manifest schema version 1")
    if manifest["split"] not in ("dev", "holdout"):
        raise ValueError("Unknown release split")
    for key in ("bridge_sha256", "scorer_sha256", "authority_sha256"):
        _pin(manifest[key])
    engines = manifest["engine_pins"]
    _keys(engines, ("pins", "native_code_sha256", "native_registry_sha256"), "engine pins")
    for key in ("pins", "native_code_sha256", "native_registry_sha256"):
        fields = ("baseline", "candidate", "adapter") if key == "native_code_sha256" else ("baseline", "candidate")
        _keys(engines[key], fields, key)
        for pin in engines[key].values():
            if key == "pins":
                if not isinstance(pin, str) or re.fullmatch(r"[0-9a-f]{40}", pin) is None:
                    raise ValueError("Expected an exact evaluator commit ID")
            else:
                _pin(pin)
    if not isinstance(manifest["cases"], dict) or not isinstance(manifest["captures"], list):
        raise ValueError("Expected case hash object and exact capture list")
    for case_id, input_sha256 in manifest["cases"].items():
        _id(case_id)
        _pin(input_sha256)

    def path_key(name):
        return unicodedata.normalize("NFC", name).casefold()

    paths = {path_key(manifest_name)}
    sources = set()
    assets = [(manifest[key], False) for key in ("facts", "review_manifest", "gold")]
    assets.extend((item, True) for item in manifest["captures"])
    for asset, capture in assets:
        _keys(asset, ("path", "sha256", "source_id") if capture else ("path", "sha256"), "release asset")
        path = path_key(_path(asset["path"]).as_posix())
        _pin(asset["sha256"])
        if path in paths:
            raise ValueError("Duplicate release path")
        paths.add(path)
        if capture:
            source = asset["source_id"]
            _id(source)
            if source in sources:
                raise ValueError("Duplicate capture source ID")
            sources.add(source)


def _read_input(root_fd, asset):
    path = _path(asset["path"])
    with ExitStack() as stack:
        parent = root_fd
        for part in path.parts[:-1]:
            parent = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=parent)
            stack.callback(os.close, parent)
        fd = os.open(path.name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=parent)
        stream = stack.enter_context(os.fdopen(fd, "rb"))
        info = os.fstat(stream.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
            raise ValueError(f"{path} must be a regular file with one link")
        raw = stream.read()
    if digest(raw) != asset["sha256"]:
        raise ValueError(f"{path} does not match its pinned SHA-256")
    return raw


def _load(filename, expected):
    path = ROOT / filename
    raw = path.read_bytes()
    if digest(raw) != expected:
        raise ValueError(f"{filename} does not match its pinned SHA-256")
    module = ModuleType("_release_" + path.stem)
    module.__file__ = str(path)
    exec(compile(raw, str(path), "exec"), module.__dict__)
    return module


def _case_hashes(rows, key):
    if not isinstance(rows, list):
        raise ValueError("Expected release case rows")
    indexed = {}
    for row in rows:
        if not isinstance(row, dict) or not {"case_id", key} <= row.keys():
            raise ValueError("Missing case identity or hash")
        case_id, pin = row["case_id"], row[key]
        _id(case_id)
        _pin(pin)
        if case_id in indexed:
            raise ValueError("Duplicate case ID in release")
        indexed[case_id] = pin
    return indexed


def _sync_directory(path):
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def _verified_files(directory, digests):
    fd = os.open(directory, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        return {name: _read_input(fd, {"path": name, "sha256": value}) for name, value in digests.items()}
    finally:
        os.close(fd)


def _publish(directory, name, files):
    checksums = {filename: digest(raw) for filename, raw in files.items()}
    with TemporaryDirectory(prefix=".staged-", dir=directory) as temporary:
        staged = Path(temporary) / name
        staged.mkdir()
        for filename, raw in files.items():
            with (staged / filename).open("xb") as stream:
                stream.write(raw)
                stream.flush()
                os.fsync(stream.fileno())
        _verified_files(staged, checksums)
        _sync_directory(staged)
        staged.rename(directory / name)
        _sync_directory(directory)
    return checksums


def run(manifest_path, out, *, expected_sha256):
    """Verify exact pins, seal prediction files, and only then open gold."""
    _pin(expected_sha256)
    if os.path.lexists(out):
        raise FileExistsError(f"Release output already exists: {out}")
    root_fd = os.open(manifest_path.parent, os.O_RDONLY | os.O_DIRECTORY)
    try:
        return _run(root_fd, manifest_path.name, out, expected_sha256)
    finally:
        os.close(root_fd)


def _run(root_fd, manifest_name, out, expected_sha256):
    manifest = _json(_read_input(root_fd, {"path": manifest_name, "sha256": expected_sha256}))
    _validate_manifest(manifest, manifest_name)
    bridge = _load("prediction_bridge.py", manifest["bridge_sha256"])
    scorer = _load("score_typed.py", manifest["scorer_sha256"])
    raw = _read_input(root_fd, manifest["facts"])
    packet = _json(raw)
    if not isinstance(packet, dict) or packet.get("split") != manifest["split"]:
        raise ValueError("Facts packet split differs from the release")
    if _case_hashes(packet.get("cases"), "fact_hash") != manifest["cases"]:
        raise ValueError("Fact case hashes differ from the release")
    review = _read_input(root_fd, manifest["review_manifest"])
    captures = manifest["captures"]
    predictions, receipt = bridge.predict(
        raw, expected_sha256=manifest["facts"]["sha256"], expected_split=manifest["split"],
        review_manifest=review, expected_manifest_sha256=manifest["review_manifest"]["sha256"],
        expected_engine_pins=manifest["engine_pins"],
        captures=((item["source_id"], _read_input(root_fd, item)) for item in captures),
        capture_pins={item["source_id"]: item["sha256"] for item in captures},
    )
    authority = receipt["scoring_authority"]
    if digest(bridge.canonical(authority)) != manifest["authority_sha256"]:
        raise ValueError("Scoring authority differs from the release")
    for document in (*predictions.values(), receipt):
        if (document["fixture_sha256"], document["registry_sha256"]) != (
            manifest["facts"]["sha256"], manifest["authority_sha256"]
        ) or _case_hashes(document["rows"], "input_sha256") != manifest["cases"]:
            raise ValueError("Predictions or receipt do not align with the release")

    def encode(value):
        return bridge.canonical(value) + b"\n"

    artifacts = {f"{method}.json": encode(value) for method, value in predictions.items()}
    artifacts["receipt.json"] = encode(receipt)
    seal = dict(schema_version=1, release_sha256=expected_sha256, split=manifest["split"],
                artifacts={name: digest(value) for name, value in artifacts.items()})
    out.mkdir(mode=0o700)
    _sync_directory(out.parent)
    sealed_dir = out / "predictions"
    sealed_hashes = _publish(out, "predictions", artifacts | {"seal.json": encode(seal)})
    sealed = _verified_files(sealed_dir, sealed_hashes)

    gold_raw = _read_input(root_fd, manifest["gold"])
    gold = scorer.loads_json(gold_raw.decode("utf-8"))
    if not isinstance(gold, dict) or scorer._ids(gold.get("registry_clause_ids"), "gold.registry_clause_ids") != (
        authority["canonical_roles"].keys()
    ):
        raise ValueError("Gold clause namespace differs from the reviewed authority")
    baseline, candidate = (scorer.loads_json(sealed[f"{method}.json"]) for method in ("baseline", "candidate"))
    result = scorer.render_json(scorer.score(gold, baseline, candidate)).encode("utf-8")
    _verified_files(sealed_dir, sealed_hashes)
    custody = dict(schema_version=1, status="custody_verified", release_sha256=expected_sha256,
                   prediction_seal_sha256=sealed_hashes["seal.json"], gold_sha256=digest(gold_raw),
                   score_sha256=digest(result))
    _publish(out, "result", {"score.json": result, "custody.json": encode(custody)})
    return custody


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("out", type=Path, help="new local output directory")
    parser.add_argument("--manifest-sha256", required=True, help="independently supplied release manifest digest")
    args = parser.parse_args(argv)

    def stop(_signal, _frame):
        raise KeyboardInterrupt

    previous = signal.signal(signal.SIGTERM, stop)
    try:
        try:
            run(args.manifest, args.out, expected_sha256=args.manifest_sha256)
        except KeyboardInterrupt:
            parser.exit(130, "Release cancelled. Only completed atomic stages may remain.\n")
        except (ValueError, OSError) as error:
            parser.error(str(error))
    finally:
        signal.signal(signal.SIGTERM, previous)
    print(args.out / "result" / "custody.json")


if __name__ == "__main__":
    main()
