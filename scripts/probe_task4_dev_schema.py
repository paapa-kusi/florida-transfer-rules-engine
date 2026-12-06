"""Check whether the two allowlisted dev projections supply scoring metadata."""

import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path


FACTS_SHA256 = "02feed11da7a947c833a97fd6c31cf87bd2db78bb6166abbb5932ad9305bd449"
GOLD_SHA256 = "e1737d3f9f762c123b889e359bcfe05307aacfd0c5a3b3e03896d5ad943fbfb7"
REQUIRED_DECISIONS = {"eligible", "exclusion_reason", "ambiguity_receipt", "allowed_version_ids"}


def probe(facts_raw, gold_raw):
    if (sha256(facts_raw).hexdigest(), sha256(gold_raw).hexdigest()) != (FACTS_SHA256, GOLD_SHA256):
        raise ValueError("Expected the exact allowlisted development projections")
    facts = json.loads(facts_raw)["cases"]
    gold = json.loads(gold_raw)

    def identities(rows):
        indexed = {row["case_id"]: row["fact_hash"] for row in rows}
        if len(indexed) != len(rows):
            raise ValueError("Duplicate case IDs")
        return indexed

    if identities(facts) != identities(gold):
        raise ValueError("Development case IDs or fact hashes disagree")
    family_ids = {row.get("family_id") for row in facts}
    missing = Counter(
        key for fact, label in zip(sorted(facts, key=lambda row: row["case_id"]),
                                  sorted(gold, key=lambda row: row["case_id"]), strict=True)
        for key in REQUIRED_DECISIONS - fact.keys() - label.keys() - label["primary"].keys()
    )
    return {
        "case_id_and_fact_hash_matches": len(facts),
        "family_count": len(family_ids - {None}),
        "rows_missing_family_id": sum(not row.get("family_id") for row in facts),
        "gold_row_fields": sorted(set.intersection(*(set(row) for row in gold))),
        "gold_primary_fields": sorted(set.intersection(*(set(row["primary"]) for row in gold))),
        "missing_scoring_decisions": dict(missing),
        "score_ready": not missing and all(row.get("family_id") for row in facts),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("facts", type=Path)
    parser.add_argument("gold", type=Path)
    args = parser.parse_args()
    print(json.dumps(probe(args.facts.read_bytes(), args.gold.read_bytes()), sort_keys=True, indent=2))
