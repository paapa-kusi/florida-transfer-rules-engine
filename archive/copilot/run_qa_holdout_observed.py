"""Seal paired local baseline predictions for the independently adjudicated pilot."""

import argparse
from hashlib import sha256
import json
import re
from pathlib import Path

from benchmarks.copilot.qa.validate_corpus import CORPUS_FILES
from benchmarks.copilot.run_qa import ROOT, _baseline_search, _predict
from copilot.ollama import LocalModel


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


def _rows_for_holdout(manifest_path, seal_path, expected_sha):
    seal = json.loads(_verified_document(seal_path, expected_sha))
    if not re.fullmatch(r"[a-f0-9]{64}", seal["gold_sha256"]):
        raise ValueError("adjudication seal must bind an independent label digest")
    manifest = json.loads(_verified_document(manifest_path, seal["manifest_sha256"]))
    ids = set(manifest["source_family"]["holdout"])
    if set(seal["holdout_ids"]) != ids or len(seal["holdout_ids"]) != len(ids):
        raise ValueError("adjudication seal does not cover the exact held-out cohort")
    packets = _verified_packet(manifest)
    selected = _select_questions(packets["questions.jsonl"], ids)
    evidence = [json.loads(line) for line in packets["evidence.jsonl"].splitlines()]
    return selected, evidence, seal["manifest_sha256"]


def _select_questions(raw, ids):
    questions = [json.loads(line) for line in raw.splitlines()]
    selected = [row for row in questions if row["id"] in ids]
    if {row["id"] for row in selected} != ids or len(selected) != len(ids):
        raise ValueError("held-out question identities do not match")
    return selected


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
    model.check_pin()
    with args.output.open("x", encoding="utf-8") as output:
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
