"""Score response states for the frozen pilot's paired local model baselines."""

import argparse
from collections import Counter
from hashlib import sha256
import json
import math
from pathlib import Path

from benchmarks.copilot.run_qa_holdout import ROOT, verified_corpus
from benchmarks.copilot.score_qa import DISPOSITIONS, _add, _count, _metrics
from benchmarks.copilot.score_retrieval import _source_components, _verified_bytes
from score_typed import DRAWS, SEED, _percentile, _sample_weights, loads_json


CASES = 37
METHODS = ("closed_book", "naive_rag")
MODEL = "qwen2.5-coder:3b"
MODEL_DIGEST = "f72c60cabf6237b07f6e632b2c48d533cef25eda2efbd34bed21c5e9c01e6225"
SEAL_DIGEST = "47f260b29ed841765f21b941f4885f88d5ee022b5490fc88b25bbcf32f6324b8"
BASELINE_SOURCE_DIGEST = "56190660c2d603589ef807ec131c9e07fb7a49a9e35cfe65027a7ba36d56c125"
RUNNER_DIGEST = "ddecc709c5d5cb3ddbd3c56a82d446e3b0d0a2e86c64c41c6fb6ae21d849b7cd"
FAILURES = (
    "HTTPError", "JSONDecodeError", "KeyError", "TimeoutError", "UnicodeDecodeError",
    "UnicodeEncodeError", "URLError", "ValueError",
)
SPLIT = "source_family.holdout"


def _document(raw, name):
    try:
        return loads_json(raw)
    except ValueError:
        raise ValueError(f"Invalid JSON in {name}") from None


def _header_pins(seal):
    return {
        "kind": "local_baseline_run",
        "split": SPLIT,
        "case_count": CASES,
        "model": MODEL,
        "model_digest": MODEL_DIGEST,
        "seal_sha256": SEAL_DIGEST,
        "manifest_sha256": seal["manifest_sha256"],
        "baseline_source_sha256": BASELINE_SOURCE_DIGEST,
        "runner_sha256": RUNNER_DIGEST,
        "seed": 0,
        "temperature": 0,
    }


def _matches_pins(document, pins):
    return document == pins and all(type(document[key]) is type(value) for key, value in pins.items())


def _project_attempt(row):
    latency = row["latency_seconds"]
    if type(latency) not in (int, float) or not math.isfinite(latency) or latency < 0:
        raise ValueError("Invalid attempt latency")
    output, failure = row["output"], row["failure"]
    if output is None and failure in FAILURES:
        return None, failure, latency
    if (isinstance(output, dict) and output.keys() == {"disposition", "answer", "citations"}
            and failure is None and output["disposition"] in DISPOSITIONS):
        return output["disposition"], None, latency
    raise ValueError("Invalid attempt state or failure")


def _prediction_row(line):
    row = _document(line, "predictions")
    if not isinstance(row, dict) or row.keys() != {
        "id", "method", "output", "failure", "latency_seconds", "offered_clause_ids"
    }:
        raise ValueError("Invalid prediction row shape")
    return row


def _paired_attempts(rows, ids):
    indexed = {}
    expected_pairs = {(case, method) for case in ids for method in METHODS}
    for line in rows:
        row = _prediction_row(line)
        key = (row["id"], row["method"])
        if not all(isinstance(value, str) for value in key) or key not in expected_pairs or key in indexed:
            raise ValueError("Unknown or duplicate prediction case and method")
        indexed[key] = _project_attempt(row)
    if indexed.keys() != expected_pairs:
        raise ValueError("Prediction pairs differ from the exact held-out cohort")
    return indexed


def _predictions(args, ids, seal):
    receipt_raw = args.receipt.read_bytes()
    expected_receipt = {"case_count": CASES, "prediction_sha256": args.prediction_sha256}
    if not _matches_pins(_document(receipt_raw, "receipt"), expected_receipt):
        raise ValueError("Receipt does not match the pinned prediction and case count")

    rows = _verified_bytes(args.predictions, args.prediction_sha256).splitlines()
    if len(rows) != 1 + CASES * len(METHODS):
        raise ValueError("Prediction row count differs from the complete paired pilot")
    header = _document(rows[0], "prediction header")
    if not _matches_pins(header, _header_pins(seal)):
        raise ValueError("Prediction header differs from the pinned pilot run")
    return _paired_attempts(rows[1:], ids), header, sha256(receipt_raw).hexdigest()


def _references(path, seal, ids, questions):
    raw = _verified_bytes(path, seal["gold_sha256"])
    seen, references = set(), {}
    for line in raw.splitlines():
        row = _document(line, "sealed references")
        case = row.get("id") if isinstance(row, dict) else None
        if not isinstance(case, str) or case not in questions or case in seen:
            raise ValueError("Unknown or duplicate sealed reference case")
        seen.add(case)
        if case in ids:
            disposition = row.get("disposition")
            if disposition not in DISPOSITIONS:
                raise ValueError("Invalid held-out reference disposition")
            references[case] = disposition
    if seen != questions.keys() or references.keys() != ids:
        raise ValueError("Sealed references differ from the exact pilot cohort")
    return references


def _disposition_counts(disposition, reference):
    return {
        "disposition_match": _count(disposition == reference, True),
        "answer_rate": _count(disposition == "answer", True),
        "clarification_rate": _count(disposition == "clarify", True),
        "abstention_rate": _count(disposition == "abstain", True),
        "abstention_recall": _count(disposition == "abstain", reference == "abstain"),
    }


def _clustered_counts(predictions, references, components):
    counts = {}
    for component in components:
        first, second = ({}, {})
        for case in component:
            left, right = (predictions[case, method][0] for method in METHODS)
            _add(first, _disposition_counts(left, references[case]))
            _add(second, _disposition_counts(right, references[case]))
        for name, tally in first.items():
            counts.setdefault(name, []).append(tally + second[name])
    return counts


def _rate_report(predictions, references, components):
    counts = _clustered_counts(predictions, references, components)
    metrics = _metrics(counts, _sample_weights(len(components)))
    for metric in metrics.values():
        metric[METHODS[0]] = metric.pop("baseline")
        metric[METHODS[1]] = metric.pop("candidate")
    return metrics


def _method_report(attempts):
    states = Counter(disposition for disposition, _, _ in attempts)
    failures = Counter(failure for _, failure, _ in attempts if failure is not None)
    latency = sorted(elapsed for _, _, elapsed in attempts)
    return {
        "n": len(attempts),
        "valid": len(attempts) - sum(failures.values()),
        "dispositions": {state: states[state] for state in DISPOSITIONS},
        "runner_failures": dict(sorted(failures.items())),
        "latency_seconds": {"n": len(latency), "p50": _percentile(latency, .5), "p95": _percentile(latency, .95)},
    }


def _paired_matches(predictions, references):
    pairs = Counter(tuple(predictions[case, method][0] == reference for method in METHODS)
                    for case, reference in references.items())
    return {
        "n": len(references),
        "both_match": pairs[True, True],
        "closed_book_only": pairs[True, False],
        "naive_rag_only": pairs[False, True],
        "neither_matches": pairs[False, False],
        "both_valid": sum(all(predictions[case, method][0] is not None for method in METHODS)
                          for case in references),
    }


def score(args):
    seal = _document(_verified_bytes(args.seal, SEAL_DIGEST), "seal")
    _, questions, _, holdout = verified_corpus(ROOT / "split_manifest.json", seal)
    ids = set(holdout)
    if len(ids) != CASES:
        raise ValueError("Expected 37 distinct held-out cases")
    predictions, header, receipt_digest = _predictions(args, ids, seal)
    components = _source_components([questions[case] for case in holdout])
    references = _references(args.labels, seal, ids, questions)
    reference_counts = Counter(references.values())
    return {
        "run": header,
        "prediction_sha256": args.prediction_sha256,
        "prediction_receipt_sha256": receipt_digest,
        "gold_sha256": seal["gold_sha256"],
        "reference_dispositions": {state: reference_counts[state] for state in DISPOSITIONS},
        "scoring_unit": "one declared response state per question and method",
        "unmeasured": ["answer correctness", "citation quality", "answer safety"],
        "bootstrap": {
            "unit": "connected component of documented question source groups",
            "draws": DRAWS, "seed": SEED, "confidence_level": .95,
            "cluster_count": len(components), "cluster_sizes": sorted(map(len, components)),
        },
        "methods": {method: _method_report([predictions[case, method] for case in holdout])
                    for method in METHODS},
        "paired_disposition_matches": _paired_matches(predictions, references),
        "metrics": _rate_report(predictions, references, components),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seal", required=True, type=Path)
    parser.add_argument("--predictions", required=True, type=Path)
    parser.add_argument("--prediction-sha256", required=True)
    parser.add_argument("--receipt", required=True, type=Path)
    parser.add_argument("--labels", required=True, type=Path)
    print(json.dumps(score(parser.parse_args()), indent=2))


if __name__ == "__main__":
    main()
