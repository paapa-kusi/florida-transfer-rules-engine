"""Measure source-page retrieval on the pilot's development split."""

import argparse
from collections import Counter
import json
from pathlib import Path
from time import perf_counter

from benchmarks.copilot.run_qa import ROOT, _rows
from copilot.course_eval import make_retriever
from copilot.ollama import LocalModel
from score_typed import _wilson


class IndexedVectors:
    def __init__(self, model, questions, passages):
        self.queries = dict(zip(questions, model.encode([f"search_query: {q}" for q in questions]), strict=True))
        self.passages = dict(zip(passages, model.encode([f"search_document: {p}" for p in passages]), strict=True))

    def encode(self, texts):
        return [self.queries[texts[0]], *(self.passages[text] for text in texts[1:])]


def _relevant_sources(path, dev_ids, field):
    rows = [json.loads(line) for line in path.read_text().splitlines()]
    return {row["id"]: {ref["source_id"] for ref in row[field]} for row in rows if row["id"] in dev_ids}


def _metrics(ranker, cases, passages, page_ids, expected):
    matches = Counter()
    for case in cases:
        ranked = ranker(case["question"], passages).indices
        for depth in (1, 5):
            matches[depth] += bool({page_ids[index] for index in ranked[:depth]} & expected[case["id"]])
    return {
        str(depth): {
            "hits": matches[depth],
            "n": len(cases),
            "wilson_95": _wilson(matches[depth], len(cases)),
        }
        for depth in (1, 5)
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("labels_a", type=Path)
    parser.add_argument("labels_b", type=Path)
    args = parser.parse_args()
    model = LocalModel("nomic-embed-text:v1.5", "0a109f422b47e3a30ba2b10eca18548e944e8a23073ee3f3e947efcf3c45e59f",
                       timeout=300)
    manifest = json.loads((ROOT / "split_manifest.json").read_bytes())
    dev_ids = set(manifest["source_family"]["development"])
    cases = [row for row in _rows("questions.jsonl") if row["id"] in dev_ids]
    labels_a = _relevant_sources(args.labels_a, dev_ids, "evidence")
    labels_b = _relevant_sources(args.labels_b, dev_ids, "citations")
    expected = {row_id: labels_a[row_id] & labels_b[row_id] for row_id in dev_ids}
    if not all(expected.values()):
        raise ValueError("every development case requires a shared labeled source page")
    index = _rows("evidence.jsonl")
    pages = [row["source_id"] for row in index]
    passages = [row["text"] for row in index]
    start = perf_counter()
    vectors = IndexedVectors(model, [row["question"] for row in cases], passages)
    encoded_in = perf_counter() - start
    report = {
        "model": model.name,
        "digest": model.digest,
        "case_count": len(cases),
        "passages": len(passages),
        "encode_seconds": round(encoded_in, 3),
        "metrics": {
            kind: _metrics(make_retriever(kind, vectors), cases, passages, pages, expected)
            for kind in ("bm25", "embedding", "hybrid")
        },
    }
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
