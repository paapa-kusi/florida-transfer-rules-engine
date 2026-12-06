"""Score frozen course-entry proposals against the reviewed authority fixture."""
import argparse
import ast
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

from benchmarks.planner.extraction.candidate import CATALOGS
from score_typed import loads_json

HERE = Path(__file__).resolve().parent
AUTHORITY = HERE.parent / "authority.json"
FROZEN_AUTHORITY = "e517d6f161bdbaaa4273a79b4a66fd5d013ec5e1e572850af7c26d7d032a2d13"

def complexity(path):
    tree = ast.parse(path.read_text())
    functions = [node for node in ast.walk(tree) if isinstance(node, ast.FunctionDef)]
    decision_nodes = (ast.If, ast.IfExp, ast.For, ast.While, ast.ExceptHandler)
    return {function.name: 1 + sum(
        int(isinstance(node, decision_nodes))
        + (len(node.values) - 1 if isinstance(node, ast.BoolOp) else 0)
        + (1 + len(node.ifs) if isinstance(node, ast.comprehension) else 0)
        for node in ast.walk(function)
    ) for function in functions}

def key(catalog, course):
    return (catalog["institution"], catalog["catalog_year"], course["code"])

def groups_set(groups):
    return {(frozenset(group["any_of"]), group["minimum_grade"]) for group in groups}

def grouped_edges(groups):
    return {code for group in groups for code in group["any_of"]}

def compare(expected, proposals):
    result = {"record_matches": 0, "machine_parsed": 0, "exact_groups": 0,
              "exact_nonempty_groups": 0, "labeled_nonempty_groups": 0,
              "true_edge_proposals": 0, "edge_proposals": 0, "reviewed_edges": 0,
              "union_edges": 0, "true_union_edges": 0,
              "scope_limited_reviewed_records": 0, "corequisite_flags": 0}
    details = []
    for record_key, course in expected.items():
        eligible = [p for p in proposals.get(record_key, []) if p["page"] == course["page"]]
        match = len(eligible) == 1
        candidate = eligible[0] if match else {"status": "missing_or_ambiguous", "groups": None,
                                               "directed_edge_candidates": [], "flags": []}
        result["record_matches"] += int(match)
        expected_groups = groups_set(course["groups"])
        expected_edges = grouped_edges(course["groups"])
        proposed_edges = set(candidate["directed_edge_candidates"])
        parsed = candidate["groups"] is not None
        exact = parsed and groups_set(candidate["groups"]) == expected_groups
        result["machine_parsed"] += int(parsed)
        result["exact_groups"] += int(exact)
        result["exact_nonempty_groups"] += int(exact and bool(expected_groups))
        result["labeled_nonempty_groups"] += int(bool(expected_groups))
        result["true_edge_proposals"] += len(expected_edges & proposed_edges)
        result["edge_proposals"] += len(proposed_edges)
        result["reviewed_edges"] += len(expected_edges)
        all_proposed_edges = proposed_edges | grouped_edges(candidate["groups"] or [])
        result["union_edges"] += len(all_proposed_edges)
        result["true_union_edges"] += len(all_proposed_edges & expected_edges)
        result["scope_limited_reviewed_records"] += int(bool(course["scope_limits"]))
        result["corequisite_flags"] += int("corequisite_unparsed" in candidate["flags"])
        details.append({"course": list(record_key), "page": course["page"], "status": candidate["status"],
                        "exact_groups": exact, "flags": candidate["flags"],
                        "missing_edges": sorted(expected_edges - proposed_edges),
                        "extra_edges": sorted(proposed_edges - expected_edges),
                        "missing_union_edges": sorted(expected_edges - all_proposed_edges)})
    result["reviewed_records"] = len(expected)
    return result, details

def proposals_by_key(candidate):
    sources = [(row["institution"], row["catalog_year"], row["pdf_sha256"], row["pages_attempted"])
               for row in candidate["catalogs"]]
    if tuple(sources) != CATALOGS:
        raise ValueError("Proposal source pins or pages differ")
    proposals = {}
    for catalog in candidate["catalogs"]:
        for course in catalog["courses"]:
            if course["page"] not in catalog["pages_attempted"]:
                raise ValueError("Proposal located outside parsed pages")
            proposals.setdefault(key(catalog, course), []).append(course)
    return proposals


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidates", type=Path)
    args = parser.parse_args()
    parser_path = HERE / "candidate.py"
    candidate_digest = sha256(parser_path.read_bytes()).hexdigest()
    candidate = loads_json(args.candidates.read_bytes(), max_depth=10)
    if candidate["implementation_sha256"] != candidate_digest:
        raise ValueError("Proposal implementation pin differs")
    authority_bytes = AUTHORITY.read_bytes()
    authority_digest = sha256(authority_bytes).hexdigest()
    if authority_digest != FROZEN_AUTHORITY:
        raise ValueError("Reference authority differs from the reviewed fixture")
    authority = json.loads(authority_bytes)
    expected = {key(catalog, course): course for catalog in authority["catalogs"] for course in catalog["courses"]}
    counts, details = compare(expected, proposals_by_key(candidate))
    candidate_cc = complexity(parser_path)
    scorer_cc = complexity(Path(__file__))
    assert max(candidate_cc.values()) <= 10, candidate_cc
    assert max(scorer_cc.values()) <= 10, scorer_cc
    results = {"counts": counts, "statuses": dict(Counter(row["status"] for row in details)),
               "details": details, "candidate_elapsed_seconds": candidate["elapsed_seconds"],
               "candidate_sha256": candidate_digest, "authority_sha256": authority_digest,
               "candidate_function_cc": candidate_cc, "scorer_function_cc": scorer_cc}
    print(json.dumps(results, indent=2))

if __name__ == "__main__":
    main()
