"""Guard a fixed public development subset against lexical retrieval regressions."""

import json

from benchmarks.copilot.run_qa import ROOT, _baseline_search, _rows


# The first development question at each school, with a page selected by both labelers.
PUBLIC_REFERENCES = {
    "uf01-01": "uf-faq",
    "ucf03-01": "ucf-credit",
    "fsu01-01": "fsu-faq",
    "usf01-01": "usf-faq",
}


def main():
    manifest = json.loads((ROOT / "split_manifest.json").read_bytes())
    if not PUBLIC_REFERENCES.keys() <= set(manifest["source_family"]["development"]):
        raise ValueError("regression references must be within the development split")
    questions = {row["id"]: row["question"] for row in _rows("questions.jsonl")}
    search = _baseline_search(_rows("evidence.jsonl"))
    misses = [
        case_id for case_id, source in PUBLIC_REFERENCES.items()
        if not any(clause_id.partition(":")[0] == source for clause_id in search(questions[case_id]))
    ]
    if misses:
        raise ValueError(f"public development source missing from top five: {', '.join(misses)}")
    print(f"Public development source retrieved in the top five for {len(PUBLIC_REFERENCES)} cases")


if __name__ == "__main__":
    main()
