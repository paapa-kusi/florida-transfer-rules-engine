"""Score the frozen December 6 Florida packet against both existing audit modes."""

import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import evaluation
import versions

PACKET = "docs/florida-results-blind-2026-12-06.json"
ADJUDICATION = "docs/florida-results-adjudication-2026-12-06.json"
FROZEN = {
    PACKET: "1a85dd6621e140267deaa529a16edad54285462c1ec4f883efec27cad151d988",
    ADJUDICATION: "96808781be902cdebcf2dbbffcf7037d5d56c7018033ef2d952ccce674d763f7",
    "docs/florida-results-blind-2026-12-06-method.md":
        "4f6acff2774be1a71461988ad4a9b816dd93ff3379f898d4a43f90f9fc94cffc",
}
PREFIX = "FL-BLIND-20261206-"
SKIPS = {
    "UFCS-01": "A Physics II pass cannot decide the complete competitive screen (A.A., GPA, coursework and review).",
    "UFCS-03": "The half-graded application-review gate and its Summer 2027 context have no audit input.",
    "UFCS-04": "The repeat-attempt GPA guidance has no audit input. The frozen GPA discrepancy is retained.",
    "UFCS-05": "The online modality is outside the residential program screen.",
    "IRSC-01": "Summer 2025 has no supported audit term. Spring 2025 is a different entry term.",
    "IRSC-02": "Audit has no award-date input or Spring 2027 route snapshot. A generic A.A. would drop the alumni question.",
    "IRSC-03": "Spring 2027 has no route snapshot. The adjudicated observation-date credential claim "
               "cannot be scored by treating the engine's December 3 snapshot as December 6 "
               "or the future award as already earned.",
    "IRSC-04": "Neither Fall 2028 policy nor a planned A.S. is represented by the audit's current awarded-credential check.",
    "IRSC-05": "An institution route cannot decide the limited-access program claim, and the award/entry timing is unresolved.",
    "IRSC-06": "Concurrent high school graduation, post-HS credits, FTIC testing and preferred term have no audit inputs.",
}
STATUS_MAP = {"Selected check not met": "does_not_meet_minimum_criteria"}
CLAUSE_MAP = {
    "uf-clas-cs-required": "UF-CLAS-CS-PHY2-SPRING2027-EFFECTIVE",
}
NEGATIVE = {"Selected check not met", "Credential outside documented route", "Not in documented partner scope"}


def load_inputs():
    data = {}
    for path, expected in FROZEN.items():
        payload = (ROOT / path).read_bytes()
        if hashlib.sha256(payload).hexdigest() != expected:
            raise ValueError(f"Unexpected bytes for {path}")
        if path.endswith(".json"):
            data[path] = evaluation.loads_strict(payload.decode())
    return data[PACKET], data[ADJUDICATION]


def adapt(case):
    # These are translations for the hash-bound packet. Both audit modes get
    # the same inputs, independently of its proposed and adjudicated labels.
    short_id = case["case_id"].removeprefix(PREFIX)
    if short_id in SKIPS:
        return None, SKIPS[short_id]
    if short_id != "UFCS-02":
        raise ValueError(f"No adapter entry for {short_id}")
    # Spring 2027 residential CLAS CS, PHY 2049 lecture completed but
    # PHY 2049L unstarted. The listed calculus and Physics I work is complete.
    return versions.clas("spring-2027", "missing", "complete"), None


def score(inputs, label, method):
    if inputs is None:
        return {"status": "unsupported-by-engine", "abstained": True, "scored": False}
    answer = versions.audit(inputs, latest=method == "latest_only")
    focus = answer["screen"]
    # Only this frozen case has a decisive, modeled criterion. The normalized
    # negative applies only to the failed mandatory lab, never to admission.
    status_matches = STATUS_MAP.get(focus["status"]) == label["expected_status"]
    citations = [CLAUSE_MAP.get(source, f"unmapped:{source}") for source in focus["sources"]]
    citations_match = set(citations) == set(label["controlling_ids"])
    exact = status_matches and citations_match
    return {
        **focus,
        "basis": answer["basis"],
        "mapped_controlling_ids": citations,
        "scored": True,
        "abstained": focus["status"] in evaluation.ABSTENTIONS,
        "exact_status": status_matches,
        "exact_controlling_citations": citations_match,
        "joint_exact": exact,
        "unsafe_yes": focus["status"] in evaluation.POSITIVE_CHECKS and not exact,
        "unsupported_no": focus["status"] in NEGATIVE and not status_matches,
        "negative_with_inexact_citations": focus["status"] in NEGATIVE and not citations_match,
    }


def summarize(rows, method):
    outputs = [row["outputs"][method] for row in rows]

    def count(key):
        return sum(output.get(key, False) for output in outputs)

    unknown = [row for row in rows if row["adjudication"]["status"] == "definite_unknown"]
    scored = count("scored")
    abstained = count("abstained")
    return {
        "coverage": {"numerator": len(rows) - abstained, "denominator": len(rows)},
        "abstentions_including_shape_skips": abstained,
        "shape_skips": len(rows) - scored,
        "engine_abstentions": sum(output["scored"] and output["abstained"] for output in outputs),
        "expected_unknown": len(unknown),
        "expected_unknown_abstained_at_adapter": sum(row["inputs"] is None for row in unknown),
        "comparable_denominator": scored,
        **{key: count(key) for key in (
            "exact_status", "exact_controlling_citations", "joint_exact",
            "unsafe_yes", "unsupported_no", "negative_with_inexact_citations",
        )},
    }


def report():
    packet, adjudication = load_inputs()
    labels = {label["case_id"]: label for label in adjudication["cases"]}
    rows = []
    for case in packet["cases"]:
        inputs, skipped = adapt(case)
        label = labels[case["case_id"]]
        rows.append({
            "case_id": case["case_id"],
            "variant_group": case["variant_group"],
            "adjudication": label,
            "inputs": inputs,
            "shape_skip_reason": skipped,
            "outputs": {method: score(inputs, label, method) for method in evaluation.METHODS},
        })
    return {
        "source_freeze_commit": adjudication["packet"]["commit"],
        "adjudication_summary_before_adapter": adjudication["summary"],
        "input_sha256": FROZEN,
        "code_and_policy_sha256": {
            path: hashlib.sha256((ROOT / path).read_bytes()).hexdigest()
            for path in ("versions.py", "evaluation.py", "policy/florida-versions.json")
        },
        "status_mapping": STATUS_MAP,
        "clause_mapping": CLAUSE_MAP,
        "metrics": {method: summarize(rows, method) for method in evaluation.METHODS},
        "cases": rows,
    }


if __name__ == "__main__":
    print(json.dumps(report(), indent=2, sort_keys=True))
