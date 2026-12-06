"""Check the paired catalog ablation table from pinned experiment receipts."""

import argparse
from collections import Counter
from hashlib import sha256
import math
from pathlib import Path
import re

from score_typed import loads_json

ROOT = Path(__file__).resolve().parents[2]
FIXTURES = Path(__file__).resolve().parent
TABLE_START = "<!-- catalog-ablations:start -->"
TABLE_END = "<!-- catalog-ablations:end -->"
CATALOG = "Catalog pilot"
EDITION = "Unavailable edition"
EXTRACTION = "Catalog PDF pages"
UNMEASURED = "Paired time unmeasured"


def read_receipts():
    pins = loads_json((FIXTURES / "ablation-pins.json").read_bytes())
    receipts = {}
    for name, digest in pins.items():
        raw = (FIXTURES / name).read_bytes()
        if sha256(raw).hexdigest() != digest:
            raise ValueError(f"Receipt hash mismatch: {name}")
        receipts[name] = [loads_json(line) for line in raw.splitlines()] if name.endswith(".jsonl") else loads_json(
            raw, max_depth=12,
        )
    return receipts


def catalog_key(question):
    return question["institution"], question["catalog_year"]


def rate_delta(pairs):
    """Bound a paired difference with within-catalog dependence unrestricted."""
    counts = Counter(key for key, _, _ in pairs)
    n = len(pairs)
    delta = sum(with_ - without for _, without, with_ in pairs) / n
    radius = math.sqrt(2 * math.log(40) * sum((count / n) ** 2 for count in counts.values()))
    return delta, max(-1, delta - radius), min(1, delta + radius)


def table_row(component, metric, pairs, set_name, cost=UNMEASURED):
    n = len(pairs)
    before = sum(without for _, without, _ in pairs)
    after = sum(with_ for _, _, with_ in pairs)
    delta, low, high = rate_delta(pairs)
    return (
        f"| {component} | {metric} | {before}/{n} | {after}/{n} | "
        f"{delta * 100:+.1f} pp [{low * 100:+.1f}, {high * 100:+.1f}] | "
        f"{n} | {set_name} | {cost} | Cut |"
    )


def graph_pairs(questions, graph, baseline, candidate):
    pairs = []
    for question, row in zip(questions, graph, strict=True):
        if row["id"] != question["id"] or row["expected_edges"] != question["expected_edges"]:
            raise ValueError("Graph receipt does not match the frozen probe")
        if question["expected_disposition"] == "scope_unavailable":
            continue
        expected = {tuple(edge) for edge in question["expected_edges"]}
        before = {tuple(edge) for edge in row[baseline]["edges"]}
        after = {tuple(edge) for edge in row[candidate]["edges"]}
        pairs.append((catalog_key(question), before == expected, after == expected))
    return pairs


def rank_pairs(questions, methods, baseline, candidate, *, boundary=False):
    pairs = []
    for question, left, right in zip(questions, methods[baseline]["rows"], methods[candidate]["rows"], strict=True):
        if not question["id"] == left["id"] == right["id"]:
            raise ValueError("Rank receipt does not match the frozen probe")
        if (question["expected_disposition"] == "scope_unavailable") != boundary:
            continue
        before = not left["hits"] if boundary else left["exact_edges"]
        after = not right["hits"] if boundary else right["exact_edges"]
        pairs.append((catalog_key(question), before, after))
    return pairs


def extraction_pairs(authority, extraction):
    details = {tuple(row["course"]): row for row in extraction["details"]}
    pairs = []
    for catalog in authority["catalogs"]:
        key = catalog_key(catalog)
        for course in catalog["courses"]:
            detail = details[(*key, course["code"])]
            edges = {code for group in course["groups"] for code in group["any_of"]}
            pairs.extend((key, edge not in detail["missing_edges"],
                          edge not in detail["missing_union_edges"]) for edge in edges)
    return pairs


def late_p95(retrieval, name):
    p95 = retrieval["runtime"]["onnx"]["warm_query_ms"][name]["p95"]
    return f"{p95:.2f} ms p95 with, paired time unmeasured"


def table(receipts):
    questions = receipts["questions.jsonl"]
    graph = receipts["results.json"]["rows"]
    retrieval = receipts["retrieval-results.json"]
    extraction = receipts["extraction-results.json"]
    methods = retrieval["methods"]
    metric = "Complete edge sets"
    rows = [
        "| Component | Metric(s) | Without | With | Δ with 95% CI | n | Eval set | Cost/latency impact | Verdict (keep / cut) |",
        "| --- | --- | ---: | ---: | --- | ---: | --- | --- | --- |",
        table_row("Embedded graph", metric, graph_pairs(questions, graph, "direct", "graph"), CATALOG),
        table_row("BM25 prefilter", metric, graph_pairs(questions, graph, "graph", "lexical_subset"), CATALOG),
        table_row("Exact-edition rank filtering", metric,
                  rank_pairs(questions, methods, "bm25:unscoped", "bm25:scoped"), CATALOG),
        table_row("Exact-edition rank filtering", "Unavailable edition withheld",
                  rank_pairs(questions, methods, "bm25:unscoped", "bm25:scoped", boundary=True), EDITION),
        table_row("PDF group grammar", "Reviewed links recovered",
                  extraction_pairs(receipts["authority.json"], extraction), EXTRACTION,
                  f"{extraction['candidate_elapsed_seconds']:.2f} s full extraction, paired time unmeasured"),
    ]
    variants = (
        ("Context headers", "bm25:scoped", "bm25+header:scoped", UNMEASURED),
        ("Nomic dense ranking", "bm25:scoped", "embedding:scoped", UNMEASURED),
        ("Reciprocal-rank fusion", "embedding:scoped", "hybrid:scoped", UNMEASURED),
        ("ColBERT Small", "bm25:scoped", "colbert:scoped", late_p95(retrieval, "colbert")),
        ("MiniLM cross-encoder", "bm25:scoped", "cross-encoder:scoped", late_p95(retrieval, "cross_encoder")),
    )
    rows.extend(table_row(component, metric, rank_pairs(questions, methods, baseline, candidate), CATALOG, cost)
                for component, baseline, candidate, cost in variants)
    return "\n".join(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    rendered = table(read_receipts())
    if not args.check:
        print(rendered)
        return
    block = f"{TABLE_START}\n\n{rendered}\n\n{TABLE_END}"
    for name in ("README.md", "docs/ablations.md"):
        document = (ROOT / name).read_text(encoding="utf-8")
        if re.findall(f"{TABLE_START}.*?{TABLE_END}", document, re.DOTALL) != [block]:
            parser.exit(1, f"Paired ablation table differs in {name}\n")


if __name__ == "__main__":
    main()
