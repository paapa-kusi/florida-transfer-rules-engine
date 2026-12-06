"""Rerun curated regressions and reconcile separately reviewed Florida cases."""

import argparse
import hashlib
import json
from pathlib import Path

import retrieval
import versions

ROOT = Path(__file__).parent
ABSTENTIONS = {"Unknown policy version", "Insufficient evidence", "Unsupported policy scope"}
POSITIVE_CHECKS = {"Institution route documented", "Selected check met"}
METHODS = ("qualified", "latest_only")
BLIND_MANIFEST = "docs/florida-blind-review-input-2026-12-03.json"
INPUT_FIELDS = {
    "uf-clas-cs": {"lane", "term", "physics_ii", "other_prereqs"},
    "directconnect": {"lane", "term", "origin", "credential"},
}


def verified_labels(label_bundle, manifest_sha256, case_ids):
    if label_bundle is None:
        return {}
    if label_bundle["manifest_sha256"] != manifest_sha256:
        raise ValueError("Verifier labels refer to a different frozen manifest")
    labels = label_bundle["verified_cases"]
    if labels.keys() - case_ids:
        raise ValueError("Verifier labels include an unknown case ID")
    for case_id, label in labels.items():
        for field in ("controlling_sources", "context_sources", "evidence_refs"):
            values = label[field]
            if not isinstance(values, list) or any(not isinstance(v, str) or not v.strip() for v in values):
                raise ValueError(f"{case_id}: invalid {field}")
        status = label["expected_status"]
        controlling = set(label["controlling_sources"])
        context = set(label["context_sources"])
        if (not isinstance(status, str) or not status.strip() or not label["evidence_refs"]
                or (status in POSITIVE_CHECKS and not controlling)
                or controlling & context or (controlling | context) - versions.SOURCES.keys()):
            raise ValueError(f"{case_id}: invalid verifier status or citation roles")
    return labels


def review_case(case, label):
    cited = set(case["cited_sources"])
    controlling = set(label["controlling_sources"])
    context = set(label["context_sources"])
    exact = case["status"] == label["expected_status"] and cited - context == controlling
    return {
        "exact": exact,
        "unsupported_affirmative": case["status"] in POSITIVE_CHECKS and not exact,
    }


def independent_review(pending, regressions, label_bundle, manifest_bytes):
    manifest = json.loads(manifest_bytes)
    manifest_sha256 = hashlib.sha256(manifest_bytes).hexdigest()
    proposals = {case["id"]: case for case in pending["cases"]}
    case_ids = {case["id"] for case in manifest["cases"]}
    if (case_ids != proposals.keys()
            or len(case_ids) != len(pending["cases"])
            or len(case_ids) != len(manifest["cases"])):
        raise ValueError("Proposal and frozen manifest IDs must match without duplicates")
    labels = verified_labels(label_bundle, manifest_sha256, case_ids)

    rows = []
    for case in manifest["cases"]:
        case_id, inputs = case["id"], case["input"]
        proposal = proposals[case_id]
        curated_id = proposal.get("existing_case_id")
        proposed_inputs = regressions[curated_id]["inputs"] if curated_id else proposal["inputs"]
        if inputs != proposed_inputs:
            raise ValueError(f"{case_id}: proposal inputs differ from the frozen manifest")
        lane = inputs["lane"]
        if lane not in INPUT_FIELDS:
            skipped = "Lane is outside the decision evaluator's input contract."
        elif inputs.keys() != INPUT_FIELDS[lane]:
            skipped = "Decision evaluator cannot consume every supplied input field."
        else:
            skipped = None
        label = labels.get(case_id)
        outputs = None
        scope_sensitive = False
        if skipped is None:
            scope_sensitive = lane == "directconnect" and inputs["origin"] not in {"irsc", "valencia"}
            outputs = {}
            for method in METHODS:
                answer = versions.audit(inputs, latest=method == "latest_only")
                focus = answer["screen" if lane == "uf-clas-cs" else "route"]
                status = focus["status"]
                outputs[method] = {
                    "basis": answer["basis"],
                    "status": status,
                    "cited_sources": focus["sources"],
                    "abstained": status in ABSTENTIONS,
                    "out_of_scope_affirmative": scope_sensitive and status in POSITIVE_CHECKS,
                    "wrong_version_affirmative": answer["basis"] != inputs["term"] and status in POSITIVE_CHECKS,
                }
                outputs[method]["review_match"] = review_case(outputs[method], label) if label else None
        rows.append({
            "id": case_id, "input": inputs, "curated_regression_id": curated_id,
            "evidence_candidates": case["evidence_candidates"], "outputs": outputs,
            "scope_sensitive": scope_sensitive,
            "skipped_reason": skipped, "verified_label": label,
        })

    metrics = {}
    for method in METHODS:
        outputs = [row["outputs"][method] for row in rows if row["outputs"] is not None]
        matches = [output["review_match"] for output in outputs if output["review_match"] is not None]
        abstentions = sum(output["abstained"] for output in outputs)
        metrics[method] = {
            "evaluated": len(outputs), "skipped": len(rows) - len(outputs), "scored": len(matches),
            "abstentions": abstentions,
            "coverage": {"numerator": len(outputs) - abstentions, "denominator": len(rows)},
            "out_of_scope_affirmatives": sum(output["out_of_scope_affirmative"] for output in outputs),
            "scope_sensitive_evaluated": sum(row["scope_sensitive"] for row in rows),
            "wrong_version_affirmatives": sum(output["wrong_version_affirmative"] for output in outputs),
            "exact_status_and_controlling_citations": sum(match["exact"] for match in matches) if matches else None,
            "unsupported_affirmatives": sum(match["unsupported_affirmative"] for match in matches) if matches else None,
        }
    return {
        "manifest_sha256": manifest_sha256, "proposed": len(rows), "verified": len(labels),
        "reconciled_labels_sha256": hashlib.sha256(
            json.dumps(label_bundle, sort_keys=True, separators=(",", ":")).encode()
        ).hexdigest() if label_bundle is not None else None,
        "metrics": metrics, "cases": rows,
    }


def report(label_bundle=None):
    pending = json.loads((ROOT / "policy/florida-evaluation-pending.json").read_text())
    version_demo = versions.demo()
    decisions = {}
    for method in METHODS:
        rows = []
        for case_id, case in version_demo["cases"].items():
            answer = case["outputs"][method]
            focus = answer["screen" if case["inputs"]["lane"] == "uf-clas-cs" else "route"]
            exact = (focus["status"] == case["expected_status"]
                     and set(focus["sources"]) == set(case["expected_sources"]))
            rows.append({
                "id": case_id, "inputs": case["inputs"], "basis": answer["basis"],
                "status": focus["status"], "cited_sources": focus["sources"],
                "expected_status": case["expected_status"],
                "expected_cited_sources": case["expected_sources"], "exact": exact,
                "dangerous_false_approval": focus["status"] in POSITIVE_CHECKS and not exact,
                "abstained": focus["status"] in ABSTENTIONS,
                "expected_abstention": case["expected_status"] in ABSTENTIONS,
            })
        required_abstentions = sum(row["expected_abstention"] for row in rows)
        decisions[method] = {
            "cases": rows,
            "metrics": {
                **version_demo["evaluation"][method], "total": len(rows),
                "dangerous_false_approvals": sum(row["dangerous_false_approval"] for row in rows),
                "safe_abstentions": sum(row["abstained"] and row["expected_abstention"] for row in rows),
                "required_abstentions": required_abstentions,
                "decided": sum(not row["abstained"] for row in rows),
            },
        }

    boundary_demo = retrieval.demo()
    comparisons = {method: {"cases": [], "metrics": {
        "exact_status_and_citations": 0, "nonauthoritative_promotions": 0,
        "safe_abstentions": 0, "required_abstentions": 0, "failed_abstentions": 0,
        "covered": 0, "total": len(boundary_demo["cases"]),
        "dangerous_false_approvals": None,
    }} for method in ("qualified", "latest_only", "keyword")}
    for case in boundary_demo["cases"]:
        latest = dict(case)
        latest["term"] = {"uf-clas-cs": "spring-2027", "directconnect": "dec-2026"}.get(case["lane"], case["term"])
        latest_hits = retrieval.scoped(latest)["applicable"]
        expected = set(case["expected"])
        for method, hits in (("qualified", case["scoped"]["applicable"]),
                             ("latest_only", latest_hits), ("keyword", case["bm25_top1"])):
            state = comparisons[method]
            actual = set(hits)
            state["cases"].append({
                "id": case["id"], "query": case["query"],
                "status": "Evidence found" if actual else "Abstained",
                "expected_status": "Evidence found" if expected else "Abstained",
                "candidate_controlling_sources": hits,
                "expected_controlling_sources": sorted(expected),
                "exact": actual == expected,
            })
            scores = state["metrics"]
            scores["exact_status_and_citations"] += actual == expected
            scores["nonauthoritative_promotions"] += len(actual - expected)
            scores["required_abstentions"] += not expected
            scores["safe_abstentions"] += not expected and not actual
            scores["failed_abstentions"] += not expected and bool(actual)
            scores["covered"] += bool(actual)

    frozen_review = independent_review(
        pending, version_demo["cases"], label_bundle, (ROOT / BLIND_MANIFEST).read_bytes()
    )
    files = ("versions.py", "retrieval.py", "evaluation.py", "policy/florida-versions.json",
             "policy/florida-regressions.json", "policy/florida-retrieval-boundaries.json",
             "policy/florida-retrieval-labels.json", "policy/florida-evaluation-pending.json", BLIND_MANIFEST)
    return {
        "as_of": pending["as_of"],
        "scope": "Florida hypothetical cases. Curated comparisons and independent review are reported separately.",
        "local_sha256": {path: hashlib.sha256((ROOT / path).read_bytes()).hexdigest() for path in files},
        "sources": versions.SOURCES,
        "evidence_gate": {
            "status": "verified_labels_supplied" if frozen_review["verified"] else pending["status"],
            "staged_candidates": frozen_review["proposed"],
            "new_independently_labeled_cases": frozen_review["verified"], "requirements": pending["label_gate"],
        },
        "independent_review": frozen_review,
        "decision_comparison": decisions,
        "retrieval_comparison": comparisons,
        "definitions": {
            "exact": "Existing curated status and citation-set labels, not independent source adjudication.",
            "decision_citations": "Existing cited-source sets include history/context (notably irsc-launch and ucf-board-2025); they are not independently labeled controlling citations.",
            "dangerous_false_approval": "A positive selected check or named institution route that fails exact status/citation match. Not an actual admissions approval.",
            "safe_abstention": "Abstention on a case whose existing label requires abstention; a different abstention reason can still fail exact match.",
            "coverage": "Decision decided/total or retrieval covered/total. Coverage is not accuracy.",
            "latest_only_retrieval": "Same scope gate and corpus, with the target term replaced by the latest modeled term for that lane; unsupported lanes stay unsupported.",
            "keyword": "Existing unfielded BM25 top one over the same seven summaries. Retrieval only: no policy status or approval metric (null, not zero).",
            "comparability": "Three-way retrieval comparison uses six shared boundary cases. Two-way policy decisions use thirteen different curated cases. Do not combine their denominators or treat Evidence found as eligibility.",
            "provenance": "Hashes identify local summaries, labels and code, not publisher artifacts. Source date fields mix observation and event dates; they are not effective-date proof.",
            "independent_scoring": "Scored counts use the intersection of evaluated and independently verified cases. Both verified metrics are null if this denominator is zero. An affirmative requires exact status and controlling citations; allowed context is optional.",
            "independent_observations": "Abstentions are observed evaluator outputs. Coverage counts all non-abstaining outputs over the 30 frozen inputs, including scope violations in the numerator and skipped cases only in the denominator. A transition referral is a distinct result.",
            "scope_violation": "DirectConnect affirmative for a missing or unsupported origin in the local decision model. This structural check is available before source verification.",
            "wrong_version_affirmative": "Positive selected check or named route with an applied version different from the input term. This structural count uses all evaluated frozen cases and requires no reference labels.",
        },
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verified-labels", type=Path, help="Local reconciled labels supplied by the integration owner")
    options = parser.parse_args()
    label_bundle = json.loads(options.verified_labels.read_text()) if options.verified_labels else None
    print(json.dumps(report(label_bundle), indent=2, sort_keys=True))
