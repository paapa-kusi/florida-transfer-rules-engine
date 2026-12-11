"""Unblind H2: are MiniLM errors enriched for adjudicated content divergence?

Usage: .venv/bin/python -I research/scns_descriptor_audit/h2.py <labels.json>
"""
from collections import Counter
from hashlib import sha256
import json
from math import comb
from pathlib import Path
import shutil
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from score import wilson  # noqa: E402

OUT = Path(__file__).resolve().parents[2] / "build" / "research" / "scns-descriptor-audit"


def newcombe(k1, n1, k2, n2):
    """Newcombe hybrid score 95% CI for p1 - p2."""
    p1, p2 = k1 / n1, k2 / n2
    l1, u1 = wilson(k1, n1)
    l2, u2 = wilson(k2, n2)
    d = p1 - p2
    return (d - ((p1 - l1) ** 2 + (u2 - p2) ** 2) ** 0.5, d + ((u1 - p1) ** 2 + (p2 - l2) ** 2) ** 0.5)


def fisher_greater(a, b, c, d):
    """One-sided Fisher exact p for enrichment in row 1 (a = events in group 1)."""
    n1, n2, k = a + b, c + d, a + c
    total = comb(n1 + n2, k)
    return sum(comb(n1, x) * comb(n2, k - x) for x in range(a, min(n1, k) + 1)) / total


def rate(group, labels, wanted):
    k = sum(1 for row in group if labels[row["id"]]["label"] in wanted)
    return k, len(group)


def main(labels_path):
    shutil.copyfile(labels_path, OUT / "adjudication-labels.json")
    labels = json.loads(Path(labels_path).read_text())
    key = json.loads((OUT / "adjudication-key.json").read_text())
    assert {row["id"] for row in key} == set(labels), "label ids do not match the blind set"
    errors = [row for row in key if row["group"] == "error"]
    controls = [row for row in key if row["group"] == "control"]
    result = {"labels_sha256": sha256(Path(labels_path).read_bytes()).hexdigest(),
              "label_counts": {g: dict(Counter(labels[r["id"]]["label"] for r in rows))
                               for g, rows in (("error", errors), ("control", controls))}}
    for name, wanted in (("D", {"D"}), ("D_or_X", {"D", "X"})):
        ke, ne = rate(errors, labels, wanted)
        kc, nc = rate(controls, labels, wanted)
        result[name] = {"errors": [ke, ne], "controls": [kc, nc],
                        "error_rate_wilson95": wilson(ke, ne), "control_rate_wilson95": wilson(kc, nc),
                        "difference": ke / ne - kc / nc, "newcombe95": newcombe(ke, ne, kc, nc),
                        "fisher_one_sided_p": fisher_greater(ke, ne - ke, kc, nc - kc)}
    d = result["D"]
    if d["difference"] >= 0.25 and d["newcombe95"][0] > 0 and d["fisher_one_sided_p"] < 0.05:
        verdict = "supported"
    elif d["difference"] <= 0.10 or d["newcombe95"][0] <= 0:
        verdict = "falsified"
    else:
        verdict = "inconclusive"
    result["H2_verdict"] = verdict
    result["by_choice_type"] = {}
    for row in errors:
        bucket = result["by_choice_type"].setdefault(row["choice_type"], Counter())
        bucket[labels[row["id"]]["label"]] += 1
    result["d_flagged"] = sorted(
        ({"identity_key": row["key"], "group": row["group"], "choice_type": row["choice_type"]}
         for row in key if labels[row["id"]]["label"] == "D"), key=lambda r: (r["group"], r["identity_key"]))
    (OUT / "h2.json").write_text(json.dumps(result, indent=2, default=dict))
    print(json.dumps(result, indent=2, default=dict))


if __name__ == "__main__":
    main(sys.argv[1])
