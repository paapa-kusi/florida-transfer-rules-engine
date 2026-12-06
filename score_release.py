"""Seal pinned fact-only predictions, then verify and score the pinned gold."""

import argparse
from contextlib import ExitStack
import fcntl
from hashlib import sha256
import json
from math import isfinite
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
    """Parse bootstrap JSON using only code trusted before the release pins are known."""
    def unique_object(pairs):
        value = {}
        for key, item in pairs:
            if key in value:
                raise ValueError(f"duplicate JSON key {key!r}")
            value[key] = item
        return value

    try:
        document = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_object)
    except RecursionError as error:
        raise ValueError("JSON nesting exceeds the parser depth limit") from error

    pending = [(document, 1)]
    while pending:
        value, depth = pending.pop()
        if depth > 64:
            raise ValueError("JSON nesting exceeds the schema depth limit of 64")
        if isinstance(value, dict):
            pending.extend((item, depth + 1) for item in value.values())
        elif isinstance(value, list):
            pending.extend((item, depth + 1) for item in value)
        elif type(value) is float and not isfinite(value):
            raise ValueError("Non-finite JSON number")
    return document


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
    _validate_engine_pins(manifest["engine_pins"])
    if not isinstance(manifest["cases"], dict) or not isinstance(manifest["captures"], list):
        raise ValueError("Expected case hash object and exact capture list")
    for case_id, input_sha256 in manifest["cases"].items():
        _id(case_id)
        _pin(input_sha256)

    _validate_assets(manifest, manifest_name)


def _validate_engine_pins(engines):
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


def _validate_assets(manifest, manifest_name):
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


def _publish(directory, name, files, *, before_rename=None):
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
        if before_rename is not None:
            before_rename()
        destination = directory / name
        if os.path.lexists(destination):
            raise FileExistsError(f"Release stage already exists: {destination}")
        staged.rename(destination)
        _sync_directory(directory)
    return checksums


def _open_release_root(path):
    if path.anchor != "/" or ".." in path.parts:
        raise ValueError("Use a canonical release root without traversal")
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    root_fd = os.open(path.anchor, flags)
    try:
        for part in path.parts[1:]:
            child = os.open(part, flags, dir_fd=root_fd)
            os.close(root_fd)
            root_fd = child
        info = os.fstat(root_fd)
        if info.st_uid != os.geteuid() or info.st_mode & 0o077:
            raise ValueError("Release root must be private and owned by the invoking custodian")
        try:
            fcntl.flock(root_fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as error:
            raise BlockingIOError("Release root already has an active custodian") from error
        return root_fd
    except BaseException:
        os.close(root_fd)
        raise


def _write_marker(root_fd, name, payload):
    raw = (json.dumps(payload, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")
    fd = os.open(name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600, dir_fd=root_fd)
    with os.fdopen(fd, "wb") as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    os.fsync(root_fd)


def run(manifest_path, out, *, expected_sha256):
    """Reserve one local attempt, seal prediction files, and only then open gold."""
    _pin(expected_sha256)
    manifest_path, out = manifest_path.absolute(), out.absolute()
    root = manifest_path.parent
    if out.parent != root:
        raise ValueError("Output must be a new direct child of the private release root")
    root_fd = _open_release_root(root)
    try:
        try:
            os.stat(out.name, dir_fd=root_fd, follow_symlinks=False)
        except FileNotFoundError:
            pass
        else:
            raise FileExistsError(f"Release output already exists: {out}")
        manifest_raw = _read_input(root_fd, {"path": manifest_path.name, "sha256": expected_sha256})
        marker = f".release-attempt-{expected_sha256}"
        attempt = dict(release_sha256=expected_sha256, output=out.name)
        _write_marker(root_fd, f"{marker}.json", dict(attempt, status="started"))
        try:
            return _run(root_fd, manifest_path.name, _json(manifest_raw), out, expected_sha256)
        except (Exception, KeyboardInterrupt) as error:
            status = "cancelled" if isinstance(error, KeyboardInterrupt) else "failed"
            try:
                _write_marker(root_fd, f"{marker}.{status}.json",
                              dict(attempt, status=status, error_type=type(error).__name__))
            except OSError as marker_error:
                error.add_note(f"Could not record {status} marker: {marker_error}")
            raise
    finally:
        os.close(root_fd)


def _run(root_fd, manifest_name, manifest, out, expected_sha256):
    _validate_manifest(manifest, manifest_name)
    bridge = _load("prediction_bridge.py", manifest["bridge_sha256"])
    scorer = _load("score_typed.py", manifest["scorer_sha256"])
    predictions, receipt = _predict(root_fd, bridge, manifest)
    authority = _verify_predictions(bridge, predictions, receipt, manifest)
    sealed, sealed_hashes = _seal_predictions(out, root_fd, bridge, predictions, receipt, manifest, expected_sha256)
    return _publish_score(root_fd, out, scorer, bridge, sealed, sealed_hashes, authority, manifest, expected_sha256)


def _predict(root_fd, bridge, manifest):
    raw = _read_input(root_fd, manifest["facts"])
    packet = _json(raw)
    if not isinstance(packet, dict) or packet.get("split") != manifest["split"]:
        raise ValueError("Facts packet split differs from the release")
    if _case_hashes(packet.get("cases"), "fact_hash") != manifest["cases"]:
        raise ValueError("Fact case hashes differ from the release")
    review = _read_input(root_fd, manifest["review_manifest"])
    captures = manifest["captures"]
    return bridge.predict(
        raw, expected_sha256=manifest["facts"]["sha256"], expected_split=manifest["split"],
        review_manifest=review, expected_manifest_sha256=manifest["review_manifest"]["sha256"],
        expected_engine_pins=manifest["engine_pins"],
        captures=((item["source_id"], _read_input(root_fd, item)) for item in captures),
        capture_pins={item["source_id"]: item["sha256"] for item in captures},
    )


def _verify_predictions(bridge, predictions, receipt, manifest):
    authority = receipt["scoring_authority"]
    if digest(bridge.canonical(authority)) != manifest["authority_sha256"]:
        raise ValueError("Scoring authority differs from the release")
    for document in (*predictions.values(), receipt):
        if (document["fixture_sha256"], document["registry_sha256"]) != (
            manifest["facts"]["sha256"], manifest["authority_sha256"]
        ) or _case_hashes(document["rows"], "input_sha256") != manifest["cases"]:
            raise ValueError("Predictions or receipt do not align with the release")

    return authority


def _seal_predictions(out, root_fd, bridge, predictions, receipt, manifest, expected_sha256):
    def encode(value):
        return bridge.canonical(value) + b"\n"

    artifacts = {f"{method}.json": encode(value) for method, value in predictions.items()}
    artifacts["receipt.json"] = encode(receipt)
    seal = dict(schema_version=1, release_sha256=expected_sha256, split=manifest["split"],
                artifacts={name: digest(value) for name, value in artifacts.items()})
    os.mkdir(out.name, mode=0o700, dir_fd=root_fd)
    os.fsync(root_fd)
    sealed_dir = out / "predictions"
    sealed_hashes = _publish(out, "predictions", artifacts | {"seal.json": encode(seal)})
    return _verified_files(sealed_dir, sealed_hashes), sealed_hashes


def _publish_score(root_fd, out, scorer, bridge, sealed, sealed_hashes, authority, manifest, expected_sha256):
    gold_raw = _read_input(root_fd, manifest["gold"])
    gold = scorer.loads_json(gold_raw.decode("utf-8"))
    if not isinstance(gold, dict) or scorer._ids(gold.get("registry_clause_ids"), "gold.registry_clause_ids") != (
        authority["canonical_roles"].keys()
    ):
        raise ValueError("Gold clause namespace differs from the reviewed authority")
    baseline, candidate = (scorer.loads_json(sealed[f"{method}.json"]) for method in ("baseline", "candidate"))
    result = scorer.render_json(scorer.score(gold, baseline, candidate)).encode("utf-8")
    custody = dict(schema_version=1, status="custody_verified", custody_verified=True, release_sha256=expected_sha256,
                   prediction_seal_sha256=sealed_hashes["seal.json"], gold_sha256=digest(gold_raw),
                   score_sha256=digest(result))
    _publish(out, "result", {"score.json": result, "custody.json": bridge.canonical(custody) + b"\n"},
             before_rename=lambda: _verified_files(out / "predictions", sealed_hashes))
    return custody


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("out", type=Path, help="new direct child of the private manifest directory")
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
