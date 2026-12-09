"""Recount the saved triage judgments without emitting labels or catalog prose."""

from collections import Counter
import json
from pathlib import Path
import sys


def main(path):
    def read(name):
        return json.loads((path / f"{name}.json").read_text())

    key = read("adjudication-key")
    labels = read("adjudication-labels")
    second_key = read("adjudication2-key")
    second_labels = read("adjudication2-labels")
    first = {row["key"]: labels[row["id"]]["label"] for row in key}
    additional = {
        row["key"]: second_labels[row["id"]]["label"]
        for row in second_key
        if row["group"] == "low_similarity_unlabeled"
    }
    primary = read("predictions")["IRSC_to_HCC"]
    lowest = sorted(primary, key=lambda row: (row["minilm"]["gold_score"], row["key"]))[:33]
    all_labels = first | additional
    counts = {}
    for group in ("error", "control"):
        selected = [row for row in key if row["group"] == group]
        counts[group] = Counter(first[row["key"]] for row in selected)
        counts[f"{group}_without_RTE"] = Counter(
            first[row["key"]] for row in selected if not row["key"].startswith("RTE|")
        )
    counts["lowest_33"] = Counter(all_labels[row["key"]] for row in lowest)
    retest = [row for row in second_key if row["group"] == "retest"]
    counts["retest_agreed"] = [
        sum(first[row["key"]] == second_labels[row["id"]]["label"] for row in retest),
        len(retest),
    ]
    print(json.dumps(counts, indent=2, sort_keys=True))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
