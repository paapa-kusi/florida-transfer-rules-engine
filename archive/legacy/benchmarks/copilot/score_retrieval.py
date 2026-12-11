"""Score frozen pilot rankings against independently adjudicated source pages."""

import argparse
from collections import Counter
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path

from benchmarks.copilot.qa.validate_corpus import ROOT, require
from benchmarks.copilot.run_qa_holdout import verified_corpus
from score_typed import DRAWS, SEED, _bootstrap, _sample_weights


METHODS = ("bm25", "embedding", "hybrid")
DEPTHS = (1, 5)
CASES = 37
MODEL = "nomic-embed-text:v1.5"
MODEL_DIGEST = "0a109f422b47e3a30ba2b10eca18548e944e8a23073ee3f3e947efcf3c45e59f"


def _verified_bytes(path, expected):
    raw = path.read_bytes()
    require(sha256(raw).hexdigest() == expected, f"Digest mismatch for {path.name}")
    return raw


def _index(rows, name):
    indexed = {row["id"]: row for row in rows}
    require(len(rows) == len(indexed), f"Duplicate IDs in {name}")
    return indexed


def _corpus(seal):
    sources, questions, evidence, ids = verified_corpus(ROOT / "split_manifest.json", seal)
    require(len(ids) == CASES, "Expected 37 distinct holdout IDs")
    return questions, ids, evidence, sources


def _verify_rankings(rows, ids, evidence):
    indexed = _index(rows, "predictions")
    require(indexed.keys() == set(ids), "Prediction case IDs differ from held-out cohort")
    rankings = {}
    for case, row in indexed.items():
        methods = row["ranked_clauses"]
        require(set(methods) == set(METHODS), "Prediction methods differ")
        for clauses in methods.values():
            require(isinstance(clauses, list), "Expected a list of ranked clauses")
            require(len(clauses) == len(set(clauses)) == max(DEPTHS), "Incomplete or duplicate ranked clauses")
            require(set(clauses) <= evidence.keys(), "Unknown ranked clause ID")
        rankings[case] = methods
    return rankings


def _predictions(args, seal, ids, evidence):
    receipt_bytes = args.receipt.read_bytes()
    receipt = json.loads(receipt_bytes)
    require(receipt == {"case_count": CASES, "prediction_sha256": args.prediction_sha256}, "Receipt does not match prediction pin")
    report = json.loads(_verified_bytes(args.predictions, args.prediction_sha256))
    pins = {
        "split": "source_family.holdout", "case_count": CASES, "passages": len(evidence),
        "manifest_sha256": seal["manifest_sha256"], "seal_sha256": args.seal_sha256,
        "model": MODEL, "model_digest": MODEL_DIGEST,
    }
    require(all(report[name] == expected for name, expected in pins.items()), "Prediction metadata differs from pilot pins")
    return _verify_rankings(report["predictions"], ids, evidence), sha256(receipt_bytes).hexdigest()


def _reference_pages(row, evidence, sources):
    pages = set()
    for group in row["acceptable_evidence_sets"]:
        for citation in group:
            clause = evidence[citation["clause_id"]]
            source = sources[clause["source_id"]]
            require(citation["source_id"] == source["id"] and citation["url"] == source["url"], "Citation page differs from corpus")
            pages.add(source["id"])
    require(pages, "A held-out case has no reference page")
    return pages


def _references(path, seal, questions, ids, evidence, sources):
    raw = _verified_bytes(path, seal["gold_sha256"])
    rows = [json.loads(line) for line in raw.splitlines()]
    indexed = _index(rows, "sealed references")
    require(indexed.keys() == questions.keys(), "Sealed reference case IDs differ from corpus")
    return {case: _reference_pages(indexed[case], evidence, sources) for case in ids}


def _source_components(rows):
    components = []
    for row in rows:
        groups, members = set(row["source_groups"]), {row["id"]}
        remaining = []
        for component_groups, component_members in components:
            if component_groups & groups:
                groups.update(component_groups)
                members.update(component_members)
            else:
                remaining.append((component_groups, component_members))
        components = remaining + [(groups, members)]
    return sorted(tuple(sorted(members)) for _, members in components)


def _outcomes(rankings, references, page_by_clause, depth):
    return {
        case: {method: bool(references[case] & {page_by_clause[clause] for clause in clauses[:depth]})
               for method, clauses in methods.items()}
        for case, methods in rankings.items()
    }


def _paired(outcomes, components, draws, first, second):
    counts = Counter((row[first], row[second]) for row in outcomes.values())
    clustered = [
        (sum(outcomes[case][first] for case in cases), len(cases),
         sum(outcomes[case][second] for case in cases), len(cases))
        for cases in components
    ]
    _, _, delta = _bootstrap(clustered, tuple(zip(*clustered)), draws)
    return {
        "first": first, "second": second, "n": len(outcomes),
        "second_minus_first": (counts[False, True] - counts[True, False]) / len(outcomes),
        "delta_interval_95": delta["interval"],
        "both_hit": counts[True, True], "first_only": counts[True, False],
        "second_only": counts[False, True], "both_miss": counts[False, False],
    }


def _metrics(rankings, references, page_by_clause, components):
    draws = _sample_weights(len(components))
    report = {}
    for depth in DEPTHS:
        outcomes = _outcomes(rankings, references, page_by_clause, depth)
        hits = {method: sum(row[method] for row in outcomes.values()) for method in METHODS}
        report[f"hit_at_{depth}"] = {
            "methods": {method: {"hits": hits[method], "n": len(outcomes)} for method in METHODS},
            "paired": [_paired(outcomes, components, draws, *pair) for pair in combinations(METHODS, 2)],
        }
    return report


def score(args):
    seal = json.loads(_verified_bytes(args.seal, args.seal_sha256))
    questions, ids, evidence, sources = _corpus(seal)
    rankings, receipt_digest = _predictions(args, seal, ids, evidence)
    components = _source_components([questions[case] for case in ids])
    references = _references(args.labels, seal, questions, ids, evidence, sources)
    page_by_clause = {key: row["source_id"] for key, row in evidence.items()}
    return {
        "split": "source_family.holdout", "case_count": CASES, "passages": len(evidence),
        "model": MODEL, "model_digest": MODEL_DIGEST,
        "manifest_sha256": seal["manifest_sha256"], "seal_sha256": args.seal_sha256,
        "prediction_sha256": args.prediction_sha256, "prediction_receipt_sha256": receipt_digest,
        "scoring_unit": "one question; any referenced source page in first k ranked clauses",
        "bootstrap": {
            "unit": "connected component of documented question source groups",
            "draws": DRAWS, "seed": SEED, "cluster_count": len(components),
            "cluster_sizes": sorted(map(len, components)),
        },
        **_metrics(rankings, references, page_by_clause, components),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seal", required=True, type=Path)
    parser.add_argument("--seal-sha256", required=True)
    parser.add_argument("--predictions", required=True, type=Path)
    parser.add_argument("--prediction-sha256", required=True)
    parser.add_argument("--receipt", required=True, type=Path)
    parser.add_argument("--labels", required=True, type=Path)
    args = parser.parse_args()
    print(json.dumps(score(args), indent=2))


if __name__ == "__main__":
    main()
