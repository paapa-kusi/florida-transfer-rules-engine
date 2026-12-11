"""Seal paired local baseline predictions for the independently adjudicated pilot."""

import argparse
from contextlib import contextmanager
from hashlib import sha256
import json
import os
import re
from pathlib import Path

from benchmarks.copilot.qa.validate_corpus import CORPUS_FILES, decode_records, validate_indexed
from benchmarks.copilot.run_qa import ROOT, _baseline_search, _predict
from copilot.ollama import LocalModel
from score_typed import loads_json


def _digest(path):
    return sha256(path.read_bytes()).hexdigest()


def _verified_document(path, digest):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError(f"expected digest differs for {path.name}")
    return raw


def _verified_packet(manifest):
    if set(manifest["sha256"]) != CORPUS_FILES:
        raise ValueError("manifest must name the exact public pilot artifacts")
    return {
        name: _verified_document(ROOT / name, manifest["sha256"][name])
        for name in sorted(CORPUS_FILES)
    }


def verified_corpus(manifest_path, seal):
    """Read and validate the same immutable public inputs for prediction or scoring."""
    if not re.fullmatch(r"[a-f0-9]{64}", seal["gold_sha256"]):
        raise ValueError("adjudication seal must bind an independent label digest")
    manifest = loads_json(_verified_document(manifest_path, seal["manifest_sha256"]))
    ids = manifest["source_family"]["holdout"]
    if not ids or len(ids) != len(set(ids)) or seal["holdout_ids"] != ids:
        raise ValueError("adjudication seal does not cover the exact held-out cohort")
    packets = _verified_packet(manifest)
    sources, questions, evidence = _validated_items(manifest, packets)
    if seal["adjudicated"] != len(questions) or seal["excluded"] != 0:
        raise ValueError("pilot adjudication must cover every question")
    return sources, questions, evidence, ids


def _rows_for_holdout(manifest_path, seal_path, expected_sha):
    seal = loads_json(_verified_document(seal_path, expected_sha))
    _, questions, evidence, ids = verified_corpus(manifest_path, seal)
    return [questions[case] for case in ids], list(evidence.values()), seal["manifest_sha256"]


def _validated_items(manifest, packets):
    items = {name: decode_records(raw, name, decoder=loads_json) for name, raw in packets.items()}
    sources = items["sources.jsonl"]
    questions = items["questions.jsonl"]
    evidence = items["evidence.jsonl"]
    validate_indexed(manifest, sources, questions, evidence)
    return sources, questions, evidence


@contextmanager
def prediction_artifact(path):
    """Reserve an attempt and publish only a complete artifact without replacing existing bytes."""
    if path.exists() or path.is_symlink():
        raise FileExistsError(path)
    staging = path.with_name(path.name + ".partial")
    with staging.open("x", encoding="utf-8") as handle:
        if path.exists() or path.is_symlink():
            staging.unlink()
            raise FileExistsError(path)
        yield handle
        handle.flush()
        os.fsync(handle.fileno())
    os.link(staging, path)
    staging.unlink()


def _generate(model, rows, index, output):
    for row in rows:
        question = row["question"]
        for method, passages in (("closed_book", {}), ("naive_rag", index(question))):
            result = _predict(model, question, passages, method)
            print(json.dumps({"id": row["id"], "method": method, **result}), file=output, flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--adjudication-seal", required=True, type=Path)
    parser.add_argument("--seal-sha256", required=True)
    parser.add_argument("--model", required=True)
    parser.add_argument("--digest", required=True)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    rows, evidence, manifest_sha = _rows_for_holdout(ROOT / "split_manifest.json", args.adjudication_seal, args.seal_sha256)
    index = _baseline_search(evidence)
    model = LocalModel(args.model, args.digest)
    with prediction_artifact(args.output) as output:
        model.check_pin()
        header = {
            "kind": "local_baseline_run",
            "split": "source_family.holdout",
            "case_count": len(rows),
            "model": args.model,
            "model_digest": args.digest,
            "seal_sha256": args.seal_sha256,
            "manifest_sha256": manifest_sha,
            "baseline_source_sha256": _digest(ROOT.parent / "run_qa.py"),
            "runner_sha256": _digest(Path(__file__)),
            "seed": model.seed,
            "temperature": 0,
        }
        print(json.dumps(header), file=output, flush=True)
        _generate(model, rows, index, output)
    print(json.dumps({"case_count": len(rows), "prediction_sha256": _digest(args.output)}))


if __name__ == "__main__":
    main()
