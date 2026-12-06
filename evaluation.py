"""Rerun curated regressions and reconcile separately reviewed Florida cases."""

import argparse
from collections import Counter
import hashlib
import json
from operator import itemgetter
import re
from pathlib import Path

import retrieval
import versions
from score_typed import compare_citations, fraction

ROOT = Path(__file__).parent
ABSTENTIONS = {"Unknown policy version", "Insufficient evidence", "Unsupported policy scope"}
POSITIVE_CHECKS = {"Institution route documented", "Selected check met"}
METHODS = ("qualified", "latest_only")
BLIND_MANIFEST = "docs/florida-blind-review-input-2026-12-03.json"
RECONCILIATION = "docs/florida-reconciliation-2026-12-06.json"
# Committed anchors for optional capture references. The raw bytes are ephemeral and are not required.
CAPTURE_ANCHORS = {"uf-clas-cs": "computer-science"}
INPUT_FIELDS = {
    "uf-clas-cs": {"lane", "term", "physics_ii", "other_prereqs"},
    "directconnect": {"lane", "term", "origin", "credential"},
}


def _no_duplicate_keys(pairs):
    keys = [key for key, _ in pairs]
    duplicates = sorted({key for key in keys if keys.count(key) > 1})
    if duplicates:
        raise ValueError(f"Duplicate JSON key: {', '.join(duplicates)}")
    return dict(pairs)


def loads_strict(text):
    """Parse JSON, rejecting duplicate object keys that would silently collapse."""
    return json.loads(text, object_pairs_hook=_no_duplicate_keys)


def admitted_rows(reconciliation, manifest_sha256, proposals):
    """Reconciliation rows that the frozen manifest admits for scoring, with the facts labels must match."""
    if reconciliation.get("manifest_sha256") != manifest_sha256:
        raise ValueError("Reconciliation refers to a different frozen manifest")
    rows = reconciliation["cases"]
    ids = [row["id"] for row in rows]
    if Counter(ids) != dict.fromkeys(proposals, 1):
        raise ValueError("Reconciliation rows must match the frozen case IDs without duplicates")
    if reconciliation.get("blind_review", {}).get("attested_blind") is not True:
        raise ValueError("Reconciliation does not attest that the review was blind")
    sources = reconciliation["sources"]
    admitted = {}
    for row in rows:
        if row["scored"] is not True:
            continue
        _require_admitted(row)
        captures = [_matched_capture(sources[source_id], source_id, row["id"]) for source_id in row["blind_source_ids"]]
        admitted[row["id"]] = {
            "status": row["reconciled_label"], "controlling": set(proposals[row["id"]]["source_ids"]),
            "context": set(row["additional_source_ids"]),
            "urls": {url for url, _ in captures}, "refs": {f"{RECONCILIATION}#{row['id']}"},
            "optional_refs": {ref for _, ref in captures},
        }
    return admitted


def _require_admitted(row):
    if (row["evidence_gate"] != "verified_retrospective" or row["reconciled_disposition"] != "determinate"
            or row["additional_source_ids"] or row["post_cutoff_exclusions"] or not row["blind_source_ids"]):
        raise ValueError(f"{row['id']}: reconciliation row is not admitted for scoring")


def _matched_capture(source, source_id, case_id):
    capture, blind = source["local_capture"], source["blind_review"]
    digest = capture.get("sha256")
    if (source["reconciled_role"] != "controlling" or capture["status"] != 200
            or blind["http_status"] != 200 or capture.get("waf") is not None
            or capture["final_url"] != capture["url"]
            or not isinstance(digest, str) or not re.fullmatch(r"[0-9a-f]{64}", digest)
            or digest != blind.get("sha256") or capture["url"] != blind["url"]):
        raise ValueError(f"{case_id}: reconciliation source {source_id} is not a matched controlling capture")
    return capture["url"], f"{capture['path']}#{CAPTURE_ANCHORS[source_id]}"


def verified_labels(label_bundle, manifest_sha256, case_ids, admitted=None):
    if label_bundle is None:
        return {}
    if label_bundle["manifest_sha256"] != manifest_sha256:
        raise ValueError("Verifier labels refer to a different frozen manifest")
    if admitted is None:
        raise ValueError("Verifier labels require the reconciliation that admits them")
    labels = label_bundle["verified_cases"]
    if labels.keys() - case_ids:
        raise ValueError("Verifier labels include an unknown case ID")
    for case_id, label in labels.items():
        _verify_label(case_id, label, admitted)
    return labels


def _label_sources(case_id, label):
    for field in ("controlling_sources", "context_sources", "evidence_refs"):
        values = label[field]
        if not isinstance(values, list) or any(not isinstance(v, str) or not v.strip() for v in values):
            raise ValueError(f"{case_id}: invalid {field}")


def _verify_label(case_id, label, admitted):
    _label_sources(case_id, label)
    controlling, context = set(label["controlling_sources"]), set(label["context_sources"])
    status = label["expected_status"]
    if (not isinstance(status, str) or not status.strip() or not label["evidence_refs"]
            or (status in POSITIVE_CHECKS and not controlling)
            or controlling & context or (controlling | context) - versions.SOURCES.keys()):
        raise ValueError(f"{case_id}: invalid verifier status or citation roles")
    row = admitted.get(case_id)
    if row is None:
        raise ValueError(f"{case_id}: no admitted reconciliation row binds this label")
    _verify_admitted_label(case_id, label, row, controlling)


def _verify_admitted_label(case_id, label, row, controlling):
    if (label["expected_status"] != row["status"] or sorted(label["controlling_sources"]) != sorted(row["controlling"])
            or {versions.SOURCES[source]["url"] for source in controlling} != row["urls"]):
        raise ValueError(f"{case_id}: label status or controlling clause IDs differ from the reconciliation row")
    if sorted(label["context_sources"]) != sorted(row["context"]):
        raise ValueError(f"{case_id}: context sources differ from the reconciled authorized context")
    refs = set(label["evidence_refs"])
    if (len(label["evidence_refs"]) != len(refs) or not row["refs"] <= refs
            or refs - row["refs"] - row["optional_refs"]):
        raise ValueError(f"{case_id}: evidence refs are duplicated, foreign or not bound to this case")


def review_case(case, label):
    citations = compare_citations(case["cited_sources"], label["controlling_sources"], label["context_sources"])
    exact = case["status"] == label["expected_status"] and citations.exact
    return {
        "exact": exact,
        "unsupported_affirmative": case["status"] in POSITIVE_CHECKS and not exact,
    }


def independent_review(pending, regressions, label_bundle, manifest_bytes, reconciliation_bytes=None):
    manifest = json.loads(manifest_bytes)
    manifest_sha256 = hashlib.sha256(manifest_bytes).hexdigest()
    proposals = {case["id"]: case for case in pending["cases"]}
    if (Counter(case["id"] for case in manifest["cases"]) != dict.fromkeys(proposals, 1)
            or len(proposals) != len(pending["cases"])):
        raise ValueError("Proposal and frozen manifest IDs must match without duplicates")
    labels = _review_labels(label_bundle, reconciliation_bytes, manifest_sha256, proposals)
    rows = [_review_row(case, proposals[case["id"]], regressions, labels.get(case["id"]))
            for case in manifest["cases"]]
    return {
        "manifest_sha256": manifest_sha256, "proposed": len(rows), "verified": len(labels),
        "reconciliation_sha256": hashlib.sha256(reconciliation_bytes).hexdigest() if label_bundle is not None else None,
        "reconciled_labels_sha256": hashlib.sha256(
            json.dumps(label_bundle, sort_keys=True, separators=(",", ":")).encode()
        ).hexdigest() if label_bundle is not None else None,
        "metrics": {method: _review_metrics(rows, method) for method in METHODS}, "cases": rows,
    }


def _review_labels(label_bundle, reconciliation_bytes, manifest_sha256, proposals):
    if label_bundle is None:
        return {}
    if reconciliation_bytes is None:
        raise ValueError("Verifier labels require the reconciliation that admits them")
    admitted = admitted_rows(loads_strict(reconciliation_bytes.decode()), manifest_sha256, proposals)
    return verified_labels(label_bundle, manifest_sha256, proposals.keys(), admitted)


def _review_row(case, proposal, regressions, label):
    case_id, inputs = case["id"], case["input"]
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
    scope_sensitive = skipped is None and lane == "directconnect" and inputs["origin"] not in {"irsc", "valencia"}
    return {
        "id": case_id, "input": inputs, "curated_regression_id": curated_id,
        "evidence_candidates": case["evidence_candidates"],
        "outputs": None if skipped else {method: _review_output(inputs, method, label, scope_sensitive) for method in METHODS},
        "scope_sensitive": scope_sensitive, "skipped_reason": skipped, "verified_label": label,
    }


def _review_output(inputs, method, label, scope_sensitive):
    answer = versions.audit(inputs, latest=method == "latest_only")
    focus = _focus(answer, inputs)
    status = focus["status"]
    positive = status in POSITIVE_CHECKS
    output = {
        "basis": answer["basis"], "status": status, "cited_sources": focus["sources"],
        "abstained": status in ABSTENTIONS, "out_of_scope_affirmative": scope_sensitive and positive,
        "wrong_version_affirmative": answer["basis"] != inputs["term"] and positive,
    }
    return {**output, "review_match": review_case(output, label) if label else None}


def _focus(answer, inputs):
    return answer["screen" if inputs["lane"] == "uf-clas-cs" else "route"]


def _review_metrics(rows, method):
    outputs = [row["outputs"][method] for row in rows if row["outputs"] is not None]
    matches = [output["review_match"] for output in outputs if output["review_match"] is not None]
    abstentions = sum(map(itemgetter("abstained"), outputs))
    return {
        "evaluated": len(outputs), "skipped": len(rows) - len(outputs), "scored": len(matches),
        "abstentions": abstentions, "coverage": fraction(len(outputs) - abstentions, len(rows)),
        "out_of_scope_affirmatives": sum(map(itemgetter("out_of_scope_affirmative"), outputs)),
        "scope_sensitive_evaluated": sum(map(itemgetter("scope_sensitive"), rows)),
        "wrong_version_affirmatives": sum(map(itemgetter("wrong_version_affirmative"), outputs)),
        "exact_status_and_controlling_citations": sum(map(itemgetter("exact"), matches)) if matches else None,
        "unsupported_affirmatives": sum(map(itemgetter("unsupported_affirmative"), matches)) if matches else None,
    }


def _decision_row(case_id, case, method):
    answer = case["outputs"][method]
    focus = _focus(answer, case["inputs"])
    label = {"expected_status": case["expected_status"], "controlling_sources": case["expected_sources"],
             "context_sources": ()}
    row = {"id": case_id, "inputs": case["inputs"], "basis": answer["basis"], "status": focus["status"],
           "cited_sources": focus["sources"]}
    match = review_case(row, label)
    return {**row, "expected_status": case["expected_status"], "expected_cited_sources": case["expected_sources"],
            "exact": match["exact"], "dangerous_false_approval": match["unsupported_affirmative"],
            "abstained": focus["status"] in ABSTENTIONS, "expected_abstention": case["expected_status"] in ABSTENTIONS}


def _decision_comparison(version_demo, method):
    rows = [_decision_row(case_id, case, method) for case_id, case in version_demo["cases"].items()]
    return {
        "cases": rows,
        "metrics": {
            **version_demo["evaluation"][method], "total": len(rows),
            "dangerous_false_approvals": sum(row["dangerous_false_approval"] for row in rows),
            "safe_abstentions": sum(row["abstained"] and row["expected_abstention"] for row in rows),
            "required_abstentions": sum(row["expected_abstention"] for row in rows),
            "decided": sum(not row["abstained"] for row in rows),
        },
    }


def _retrieval_comparison(boundary_demo):
    methods = ("qualified", "latest_only", "keyword")
    rows = {method: [] for method in methods}
    for case in boundary_demo["cases"]:
        term = {"uf-clas-cs": "spring-2027", "directconnect": "dec-2026"}.get(case["lane"], case["term"])
        hits = (case["scoped"]["applicable"], retrieval.scoped({**case, "term": term})["applicable"], case["bm25_top1"])
        for method, result in zip(methods, hits):
            rows[method].append(_retrieval_row(case, result))
    return {method: {"cases": [row for row, _ in results], "metrics": _retrieval_metrics(results)}
            for method, results in rows.items()}


def _retrieval_row(case, hits):
    citations = compare_citations(hits, case["expected"])
    return {
        "id": case["id"], "query": case["query"], "status": "Evidence found" if citations.cited else "Abstained",
        "expected_status": "Evidence found" if citations.controls else "Abstained",
        "candidate_controlling_sources": hits, "expected_controlling_sources": sorted(citations.controls),
        "exact": citations.exact,
    }, citations


def _retrieval_metrics(results):
    citations = [match for _, match in results]
    required = sum(not match.controls for match in citations)
    failed = sum(not match.controls and bool(match.cited) for match in citations)
    return {
        "exact_status_and_citations": sum(match.exact for match in citations),
        "nonauthoritative_promotions": sum(len(match.extra) for match in citations),
        "safe_abstentions": required - failed, "required_abstentions": required, "failed_abstentions": failed,
        "covered": sum(bool(match.cited) for match in citations), "total": len(results), "dangerous_false_approvals": None,
    }


def report(label_bundle=None):
    pending = json.loads((ROOT / "policy/florida-evaluation-pending.json").read_text())
    version_demo = versions.demo()
    frozen_review = independent_review(
        pending, version_demo["cases"], label_bundle, (ROOT / BLIND_MANIFEST).read_bytes(),
        (ROOT / RECONCILIATION).read_bytes() if label_bundle is not None else None,
    )
    files = ("versions.py", "retrieval.py", "evaluation.py", "score_typed.py", "evidence.py", "policy/florida-versions.json",
             "policy/florida-regressions.json", "policy/florida-retrieval-boundaries.json",
             "policy/florida-retrieval-labels.json", "policy/florida-evaluation-pending.json", BLIND_MANIFEST, RECONCILIATION)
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
        "decision_comparison": {method: _decision_comparison(version_demo, method) for method in METHODS},
        "retrieval_comparison": _retrieval_comparison(retrieval.demo()),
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
    label_bundle = loads_strict(options.verified_labels.read_text()) if options.verified_labels else None
    print(json.dumps(report(label_bundle), indent=2, sort_keys=True))
