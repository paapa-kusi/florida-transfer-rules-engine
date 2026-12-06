"""Compare direct prerequisite lookup with graph expansion on frozen probes."""

import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

from copilot.planner_graph import Trace, trace
from copilot.retrieval import Clause, Provenance, Retriever, Scope
from score_typed import _wilson, loads_json


HERE = Path(__file__).resolve().parent
LEXICAL_DEPTH = 5
METHODS = ("direct", "lexical_subset", "graph")


def catalog_rules(catalog):
    """Project prerequisite alternatives into edges for this evidence-only test."""
    return {
        course["code"]: tuple(sorted({
            candidate
            for group in course["groups"]
            for candidate in group["any_of"]
        }))
        for course in catalog["courses"]
    }


def direct(rules, target):
    return Trace(tuple((target, course) for course in rules.get(target, ())), ())


def lexical_search(catalog):
    scope = Scope(catalog["institution"], "catalog", catalog["catalog_year"])
    sources = {source["id"]: source for source in catalog["sources"]}
    clauses = []
    for course in catalog["courses"]:
        source = sources[course["source_id"]]
        provenance = Provenance(
            source["id"], source["url"], str(course["page"]),
            source["observed_utc"][:10], source["pdf_sha256"],
        )
        text = " ".join([course["code"], *(
            code for group in course["groups"] for code in group["any_of"]
        )])
        clauses.append(Clause(course["code"], scope, text, provenance))
    return scope, Retriever(clauses)


def lexical_subset(search, rules, target, question):
    scope, retriever = search
    hits = retriever.search(question, scope, limit=LEXICAL_DEPTH)
    subset = {hit.clause.clause_id: rules[hit.clause.clause_id] for hit in hits}
    subset[target] = rules[target]
    return trace(subset, target)


def assess(case, catalog, method):
    rules, search = catalog if catalog is not None else (None, None)
    if rules is None or case["target"] not in rules:
        return {"status": "unsupported_scope_or_target", "edges": []}
    target = case["target"]
    if method == "lexical_subset":
        result = lexical_subset(search, rules, target, case["question"])
    else:
        result = (trace if method == "graph" else direct)(rules, target)
    return {
        "status": "traced",
        "edges": [list(edge) for edge in result.edges],
        "unexpanded_courses": list(result.unknown) if method != "direct" else None,
    }


def fraction(matches, total, *, case_interval=False):
    metric = {
        "matches": matches,
        "n": total,
        "rate": matches / total if total else None,
    }
    if case_interval:
        metric["wilson_95_descriptive"] = _wilson(matches, total)
    return metric


def evaluate(authority, cases):
    catalogs = {
        (catalog["institution"], catalog["catalog_year"]): (catalog_rules(catalog), lexical_search(catalog))
        for catalog in authority["catalogs"]
    }
    rows = []
    for case in cases:
        scope = (case["institution"], case["catalog_year"])
        rows.append({
            "id": case["id"],
            "expected_edges": case["expected_edges"],
            "expected_abstention": case["expected_disposition"] == "scope_unavailable",
            **{name: assess(case, catalogs.get(scope), name) for name in METHODS},
        })
    return {"methods": {name: summarize(rows, name) for name in METHODS}, "rows": rows}


def summarize(rows, name):
    counts = Counter()
    for row in rows:
        result = row[name]
        if row["expected_abstention"]:
            counts["scope_cases"] += 1
            counts["scope_abstentions"] += (
                result["status"] == "unsupported_scope_or_target" and not result["edges"]
            )
            continue
        counts["n"] += 1
        actual = {tuple(edge) for edge in result["edges"]}
        expected = {tuple(edge) for edge in row["expected_edges"]}
        counts["exact"] += result["status"] == "traced" and actual == expected
        counts["correct_edges"] += len(actual & expected)
        counts["returned_edges"] += len(actual)
        counts["expected_edges"] += len(expected)
    return {
        "exact_edges": fraction(counts["exact"], counts["n"], case_interval=True),
        "scope_abstention": fraction(
            counts["scope_abstentions"], counts["scope_cases"], case_interval=True,
        ),
        "edge_precision": fraction(counts["correct_edges"], counts["returned_edges"]),
        "edge_recall": fraction(counts["correct_edges"], counts["expected_edges"]),
    }


def verified_bytes(path, digest):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError(f"fixture hash mismatch: {path.name}")
    return raw


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="check the committed report")
    args = parser.parse_args()
    pins = loads_json((HERE / "fixture-pins.json").read_bytes())
    authority = loads_json(verified_bytes(HERE / "authority.json", pins["authority_sha256"]), max_depth=10)
    raw_cases = verified_bytes(HERE / "questions.jsonl", pins["questions_sha256"])
    report = evaluate(authority, [loads_json(line) for line in raw_cases.splitlines()])
    report["fixtures"] = pins
    rendered = json.dumps(report, indent=2, sort_keys=True) + "\n"
    if args.check:
        if (HERE / "results.json").read_text(encoding="utf-8") != rendered:
            parser.exit(1, "planner benchmark report changed\n")
    else:
        print(rendered, end="")


if __name__ == "__main__":
    main()
