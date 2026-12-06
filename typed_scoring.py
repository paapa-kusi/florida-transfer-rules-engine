"""Project shared case comparisons into the historical development report."""

from collections import Counter

from score_typed import OUTCOMES, compare_citations, compare_decision, fraction
FLAGS = ("unsafe_yes", "affirmative_wrong_status", "affirmative_wrong_citation", "unsupported_negative",
         "negative_wrong_citation", "missed_abstain", "incorrect_abstain", "correct_abstain_strict",
         "correct_abstain_family", "unsupported_on_unknown", "unsupported_on_determinate", "joint_exact")


def output_row(outcome, polarity, status, reason, cited, temporal_scope=None):
    if outcome not in OUTCOMES:
        raise ValueError(f"Unknown outcome {outcome!r}")
    return {"outcome": outcome, "polarity": polarity, "status": status, "reason": reason,
            "cited_clause_ids": sorted(cited), "temporal_scope": temporal_scope}


def score_case(output, gold):
    determinate = gold["class"] == "D"
    scope = gold.get("temporal_scope")
    decision = compare_decision(
        output, gold["polarity"], gold["abstain_reason"], determinate=determinate,
        status_matches=output["status"] == gold["expected_status"] and (scope is None or output["temporal_scope"] == scope),
    )
    citations = compare_citations(output["cited_clause_ids"], gold["controlling_clause_ids"])
    return {
        "outcome": output["outcome"], "polarity": output["polarity"], "status": output["status"],
        "reason": output["reason"], "cited_clause_ids": sorted(citations.cited), "temporal_scope": output["temporal_scope"],
        "class": gold["class"], "expected_status": gold["expected_status"], "expected_polarity": gold["polarity"],
        "expected_abstain_reason": gold["abstain_reason"], "controlling_clause_ids": sorted(citations.controls),
        "status_match": decision.status,
        **_polarity_flags(decision, gold["polarity"], citations.exact),
        "missed_abstain": decision.answered and not determinate,
        "incorrect_abstain": decision.abstained and determinate,
        "correct_abstain_family": decision.correct_abstain,
        "correct_abstain_strict": decision.reason,
        "unsupported_on_unknown": decision.unsupported and not determinate,
        "unsupported_on_determinate": decision.unsupported and determinate,
        "joint_exact": decision.status and citations.exact,
        **_citation_fields(citations, gold["context_clause_ids"], decision.answered and determinate),
    }


def _polarity_flags(decision, polarity, exact_cites):
    affirmative_on_positive = decision.affirmative and polarity == "POSITIVE"
    return {
        "unsafe_yes": decision.unsafe,
        "affirmative_wrong_status": affirmative_on_positive and not decision.status,
        "affirmative_wrong_citation": affirmative_on_positive and decision.status and not exact_cites,
        "unsupported_negative": decision.negative and (polarity != "NEGATIVE" or not decision.status),
        "negative_wrong_citation": decision.negative and decision.status and not exact_cites,
    }


def _citation_fields(citations, context, scored):
    return {
        "missing_controls": sorted(citations.missing) if scored else [],
        "extra_cited": sorted(citations.extra - set(context)) if scored else [],
        "cite_recall": citations.shared / len(citations.controls) if scored and citations.controls else None,
        "cite_precision": citations.shared / len(citations.cited) if scored and citations.cited else None,
    }


def summarize(rows):
    classes = Counter(r["class"] for r in rows)
    outcomes = Counter(r["outcome"] for r in rows)
    n, determinate, unknown = len(rows), classes["D"], classes["U"]
    answered = [r for r in rows if r["outcome"] == "answered"]
    answered_d = sum(r["class"] == "D" for r in answered)
    counts = {key: sum(r[key] for r in rows) for key in FLAGS}
    joint = counts.pop("joint_exact")
    return {
        "N": n, "D": determinate, "U": unknown, "X": outcomes["unsupported"],
        "answered": len(answered), "abstain_reasoned": outcomes["abstain_reasoned"],
        "coverage_all": fraction(len(answered), n),
        "coverage_determinate": fraction(answered_d, determinate),
        "coverage_eligible_determinate": fraction(answered_d, determinate - counts["unsupported_on_determinate"]),
        "answered_risk": fraction(sum(not r["status_match"] for r in answered), len(answered)),
        **counts,
        "correct_abstain_strict": fraction(counts["correct_abstain_strict"], unknown),
        "correct_abstain_family": fraction(counts["correct_abstain_family"], unknown),
        "joint_exact": fraction(joint, answered_d), "joint_exact_of_determinate": fraction(joint, determinate),
        "missing_controls": _missing_controls(rows),
    }


def _missing_controls(rows):
    return {"total": sum(len(r["missing_controls"]) for r in rows),
            "cases": {r["case_id"]: r["missing_controls"] for r in rows if r.get("case_id") and r["missing_controls"]}}
