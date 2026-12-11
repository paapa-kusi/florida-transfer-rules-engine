"""Write label-blind paired retrieval predictions for the frozen public QA pilot."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
from time import perf_counter

from benchmarks.copilot.retrieve_dev import IndexedVectors
from benchmarks.copilot.run_qa import ROOT
from benchmarks.copilot.run_qa_holdout import _rows_for_holdout, prediction_artifact
from copilot.course_eval import make_retriever
from copilot.ollama import LocalModel


def predict(rows, evidence, model):
    passages = [row["text"] for row in evidence]
    started = perf_counter()
    vectors = IndexedVectors(model, [row["question"] for row in rows], passages)
    elapsed = round(perf_counter() - started, 3)
    methods = {name: make_retriever(name, vectors) for name in ("bm25", "embedding", "hybrid")}
    results = []
    for row in rows:
        rankings = {
            method: [evidence[index]["id"] for index in rank(row["question"], passages).indices[:5]]
            for method, rank in methods.items()
        }
        results.append({"id": row["id"], "ranked_clauses": rankings})
    return results, elapsed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--adjudication-seal", required=True, type=Path)
    parser.add_argument("--seal-sha256", required=True)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    rows, evidence, manifest_sha = _rows_for_holdout(ROOT / "split_manifest.json", args.adjudication_seal, args.seal_sha256)
    model = LocalModel("nomic-embed-text:v1.5", "0a109f422b47e3a30ba2b10eca18548e944e8a23073ee3f3e947efcf3c45e59f", timeout=300)
    with prediction_artifact(args.output) as output:
        results, elapsed = predict(rows, evidence, model)
        report = {
            "split": "source_family.holdout",
            "case_count": len(rows),
            "passages": len(evidence),
            "manifest_sha256": manifest_sha,
            "seal_sha256": args.seal_sha256,
            "model": model.name,
            "model_digest": model.digest,
            "encode_seconds": elapsed,
            "predictions": results,
        }
        json.dump(report, output, indent=2)
        output.write("\n")
    print(json.dumps({"case_count": len(rows), "prediction_sha256": sha256(args.output.read_bytes()).hexdigest()}))


if __name__ == "__main__":
    main()
