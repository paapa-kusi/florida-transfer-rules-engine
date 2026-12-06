"""Reproduce CPU late-interaction and cross-encoder ranks from verified local weights."""

import argparse
from collections import defaultdict
from hashlib import file_digest
import json
from pathlib import Path
import platform
from time import perf_counter_ns

from benchmarks.planner.evaluate import HERE, catalog_rules
from benchmarks.planner.retrieval import (
    cohort_report, document_pool, load_probe, replay_rows, scope,
)


def verify_weights(root):
    receipt = json.loads((HERE / "late-models.json").read_bytes())
    for model in receipt.values():
        for artifact in model["files"]:
            with (root / artifact["path"]).open("rb") as source:
                if file_digest(source, "sha256").hexdigest() != artifact["sha256"]:
                    raise ValueError(f"model digest changed: {artifact['path']}")
    return receipt


def predict(cases, documents, method):
    from benchmarks.planner.late_models import rank

    rows = []
    samples = []
    for case in cases:
        key = scope(case)
        pool = [doc for doc in documents if doc[0] == key]
        started = perf_counter_ns()
        scores = method(key, case["question"], [doc[2] for doc in pool]) if pool else []
        hits = [(key, pool[index][1]) for index in rank(scores)]
        if pool:
            samples.append((perf_counter_ns() - started) / 1e6)
        rows.append({"id": case["id"], "hits": hits})
    return rows, samples


def measure(cases, documents, method, trials):
    import numpy as np

    frozen, _ = predict(cases, documents, method)
    samples = []
    for _ in range(trials):
        rows, elapsed = predict(cases, documents, method)
        if rows != frozen:
            raise ValueError("ranks changed across warm trials")
        samples.extend(elapsed)
    return frozen, {"count": len(samples), "p50": float(np.percentile(samples, 50)),
                    "p95": float(np.percentile(samples, 95))}


def timed(callback, *args):
    started = perf_counter_ns()
    result = callback(*args)
    return result, (perf_counter_ns() - started) / 1e6


def build_index(colbert, documents):
    by_scope = defaultdict(list)
    for key, _, text in documents:
        by_scope[key].append(text)
    return {key: colbert.encode_documents(texts) for key, texts in by_scope.items()}


def methods(root, documents, cases):
    from benchmarks.planner.late_models import ColBERT, CrossEncoder

    colbert, colbert_ms = timed(ColBERT, root)
    cross, cross_ms = timed(CrossEncoder, root)
    index, index_ms = timed(build_index, colbert, documents)
    rankers = {
        "colbert:scoped": lambda key, query, _: colbert.score(query, index[key]),
        "cross-encoder:scoped": lambda _, query, texts: cross.score(query, texts),
    }
    truncated = [
        case["id"] for case in cases if scope(case) in index
        and len(colbert.tokenizer.encode(case["question"], add_special_tokens=False).ids)
        > colbert.QUERY_LENGTH - 3
    ]
    return rankers, {"setup_ms": {"colbert_session": colbert_ms, "colbert_index": index_ms,
                                  "cross_encoder_session": cross_ms},
                     "colbert_truncated_queries": truncated}


def runtime_info():
    import numpy
    import onnxruntime
    import tokenizers

    return {"platform": platform.platform(), "python": platform.python_version(),
            "numpy": numpy.__version__, "onnxruntime": onnxruntime.__version__,
            "tokenizers": tokenizers.__version__, "provider": "CPUExecutionProvider", "ort_threads": 1}


def evaluate(root, trials):
    receipt = verify_weights(root)
    authority, cases, pins = load_probe()
    docs = document_pool(authority)
    rules = {scope(catalog): catalog_rules(catalog) for catalog in authority["catalogs"]}
    supported = {case["id"] for case in cases if case["expected_disposition"] == "scoped_graph"}
    rankers, setup = methods(root, docs, cases)
    results = {}
    for name, ranker in rankers.items():
        ranks, timing = measure(cases, docs, ranker, trials)
        report = cohort_report(replay_rows(cases, ranks, rules, True), supported)
        results[name] = {"warm_query_ms": timing, "ranking": report}
    return {"fixtures": pins, "model_artifacts": receipt, "methods": results,
            "runtime": runtime_info(), **setup}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assets", type=Path, default=Path("build/copilot/late-interaction"))
    parser.add_argument("--trials", type=int, default=1)
    args = parser.parse_args()
    if args.trials < 1:
        parser.error("--trials must be at least one")
    print(json.dumps(evaluate(args.assets, args.trials), indent=2))


if __name__ == "__main__":
    main()
