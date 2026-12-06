"""Measure or replay retrieval on the fixed catalog development probes."""

import argparse
import json
import math
from statistics import mean
from time import perf_counter

from benchmarks.copilot.retrieve_dev import IndexedVectors
from benchmarks.planner.evaluate import HERE, catalog_rules, verified_bytes
from copilot.course_eval import make_retriever
from copilot.ollama import LocalModel
from copilot.planner_graph import trace
from score_typed import loads_json

MODEL = "nomic-embed-text:v1.5"
DIGEST = "0a109f422b47e3a30ba2b10eca18548e944e8a23073ee3f3e947efcf3c45e59f"
DEPTH = 5
METHOD_SCOPES = {
    f"{method}{header}:{scope_tag}": scoped
    for method in ("bm25", "embedding", "hybrid")
    for header in ("", "+header")
    for scope_tag, scoped in (("scoped", True), ("unscoped", False))
}
METHOD_SCOPES.update({"colbert:scoped": True, "cross-encoder:scoped": True})


def metrics(relevance, positives):
    rank = next((i for i, hit in enumerate(relevance, 1) if hit), None)
    ideal = discounted([True] * min(DEPTH, positives))
    return {
        "hit_1": int(rank == 1),
        "hit_5": int(rank is not None),
        "rr_5": round(1 / rank, 9) if rank else 0.0,
        "ndcg_5": round(discounted(relevance) / ideal, 9) if ideal else 0.0,
    }


def discounted(relevance):
    return sum(hit / math.log2(i + 1) for i, hit in enumerate(relevance, 1))


def summarize(rows):
    return {
        "hit_1": sum(row["hit_1"] for row in rows),
        "hit_5": sum(row["hit_5"] for row in rows),
        "mrr_5": round(mean(row["rr_5"] for row in rows), 9),
        "ndcg_5": round(mean(row["ndcg_5"] for row in rows), 9),
        "n": len(rows),
    }


def scope(row):
    return row["institution"], row["catalog_year"]


def serialize_courses(catalog, context_headers):
    rows = []
    for course in catalog["courses"]:
        prerequisites = [code for group in course["groups"] for code in group["any_of"]]
        title = f"{catalog['institution']} {catalog['catalog_year']} undergraduate catalog prerequisites. "
        text = " ".join([course["code"], *prerequisites])
        rows.append((scope(catalog), course["code"], title + text if context_headers else text))
    return rows


def document_pool(authority, context_headers=False):
    return [
        doc
        for catalog in authority["catalogs"]
        for doc in serialize_courses(catalog, context_headers)
    ]


def rank(query, documents, ranker):
    positions = ranker(query, [doc[2] for doc in documents]).indices[:DEPTH]
    return [(documents[index][0], documents[index][1]) for index in positions]


def expand(target, rules, hits):
    subset = {code: rules[code] for code in hits}
    if target in rules:
        subset[target] = rules[target]
    return trace(subset, target).edges


def compare(case, rules, hits):
    same_scope = [code for key, code in hits if key == scope(case)]
    expected = tuple(sorted(map(tuple, case["expected_edges"])))
    reference = {edge[0] for edge in expected}
    relevance = [key == scope(case) and code in reference for key, code in hits]
    graph = expand(case["target"], rules, same_scope)
    return {
        "hits": hits,
        "exact_edges": bool(expected) and expected == graph,
        **metrics(relevance, len(reference)),
    }


def score(cases, documents, registry, ranker, scoped):
    rows = []
    for case in cases:
        key = scope(case)
        pool = [doc for doc in documents if not scoped or doc[0] == key]
        hits = rank(case["question"], pool, ranker) if pool else []
        rows.append({"id": case["id"], **compare(case, registry.get(key, {}), hits)})
    return rows


def load_probe():
    pins = json.loads((HERE / "fixture-pins.json").read_bytes())
    authority = json.loads(verified_bytes(HERE / "authority.json", pins["authority_sha256"]))
    probe = verified_bytes(HERE / "questions.jsonl", pins["questions_sha256"])
    return authority, [json.loads(line) for line in probe.splitlines()], pins


def cohort_report(rows, positive_ids):
    supported = [row for row in rows if row["id"] in positive_ids]
    unsupported_hits = [row for row in rows if row["id"] not in positive_ids and row["hits"]]
    return {
        **summarize(supported),
        "exact_edge_sets": sum(row["exact_edges"] for row in supported),
        "scope_inappropriate_rows": len(unsupported_hits),
        "rows": rows,
    }


def results(cases, authority, methods, *, context_headers=False):
    documents = document_pool(authority, context_headers)
    rules = {scope(catalog): catalog_rules(catalog) for catalog in authority["catalogs"]}
    ids = {row["id"] for row in cases if row["expected_disposition"] == "scoped_graph"}
    return {
        f"{name}:{tag}": cohort_report(score(cases, documents, rules, ranker, scoped), ids)
        for name, ranker in methods.items()
        for tag, scoped in (("unscoped", False), ("scoped", True))
    }


def allowed_hits(rules, key, scoped):
    editions = (key,) if scoped else rules
    return {(edition, code) for edition in editions for code in rules.get(edition, ())}


def valid_hits(hits, allowed):
    return set(hits) <= allowed and len(set(hits)) == len(hits) == min(DEPTH, len(allowed))


def replay_rows(cases, ranked, rules, scoped):
    if [row["id"] for row in ranked] != [case["id"] for case in cases]:
        raise ValueError("ranking case identities changed")
    replayed = []
    for case, row in zip(cases, ranked, strict=True):
        key = scope(case)
        hits = [(tuple(edition), code) for edition, code in row["hits"]]
        allowed = allowed_hits(rules, key, scoped)
        if not valid_hits(hits, allowed):
            raise ValueError(f"invalid ranking for {case['id']}")
        replayed.append({"id": case["id"], **compare(case, rules.get(key, {}), hits)})
    return replayed


def check_replay(cases, authority, pins):
    recorded = loads_json((HERE / "retrieval-results.json").read_bytes(), max_depth=10)
    if recorded["fixtures"] != pins:
        raise ValueError("ranking fixtures changed")
    reference = make_retriever("bm25")
    expected = results(cases, authority, {"bm25": reference})
    expected.update(results(cases, authority, {"bm25+header": reference}, context_headers=True))
    rules = {scope(catalog): catalog_rules(catalog) for catalog in authority["catalogs"]}
    ids = {row["id"] for row in cases if row["expected_disposition"] == "scoped_graph"}
    if set(recorded["methods"]) != METHOD_SCOPES.keys():
        raise ValueError("ranking method roster changed")
    for method, report in recorded["methods"].items():
        if method in expected:
            actual = expected[method]
        else:
            replayed = replay_rows(cases, report["rows"], rules, METHOD_SCOPES[method])
            actual = cohort_report(replayed, ids)
        if json.loads(json.dumps(actual)) != report:
            raise ValueError(f"ranking report changed: {method}")
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--local-nomic", action="store_true")
    parser.add_argument("--context-headers", action="store_true")
    parser.add_argument("--check", action="store_true", help="re-score the published ranks without models")
    args = parser.parse_args()
    authority, cases, pins = load_probe()
    if args.check:
        return check_replay(cases, authority, pins)
    methods = {"bm25": make_retriever("bm25")}
    runtime = None
    if args.local_nomic:
        model = LocalModel(MODEL, DIGEST)
        started = perf_counter()
        cache = IndexedVectors(model, [row["question"] for row in cases],
                               [doc[2] for doc in document_pool(authority, args.context_headers)])
        runtime = {"model": MODEL, "digest": DIGEST, "encode_seconds": perf_counter() - started}
        methods.update({name: make_retriever(name, cache) for name in ("embedding", "hybrid")})
    report = {
        "fixtures": pins,
        "runtime": runtime,
        "context_headers": args.context_headers,
        "methods": results(cases, authority, methods, context_headers=args.context_headers),
    }
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
