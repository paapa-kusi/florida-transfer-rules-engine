"""One scorer for every method. Unsupported outputs are visible and never count as a correct abstain.

An output row is {outcome, polarity, status, reason, cited_clause_ids, temporal_scope} with
outcome in answered | abstain_reasoned | unsupported. A gold row is typed by labelers, not by this code.
"""

OUTCOMES = ("answered", "abstain_reasoned", "unsupported")
FLAGS = ("unsafe_yes", "affirmative_wrong_status", "affirmative_wrong_citation", "unsupported_negative",
         "negative_wrong_citation", "missed_abstain", "incorrect_abstain", "correct_abstain_strict",
         "correct_abstain_family", "unsupported_on_unknown", "unsupported_on_determinate", "joint_exact")


def output_row(outcome, polarity, status, reason, cited, temporal_scope=None):
    if outcome not in OUTCOMES:
        raise ValueError(f"Unknown outcome {outcome!r}")
    return {"outcome": outcome, "polarity": polarity, "status": status, "reason": reason,
            "cited_clause_ids": sorted(cited), "temporal_scope": temporal_scope}


def score_case(output, gold):
    answered = output["outcome"] == "answered"
    abstained = output["outcome"] == "abstain_reasoned"
    unsupported = output["outcome"] == "unsupported"
    determinate = gold["class"] == "D"
    controlling = set(gold["controlling_clause_ids"])
    context = set(gold["context_clause_ids"])
    cited = set(output["cited_clause_ids"])
    status_match = (answered and determinate and output["status"] == gold["expected_status"]
                    and (gold.get("temporal_scope") is None or output["temporal_scope"] == gold["temporal_scope"]))
    positive, negative = answered and output["polarity"] == "POSITIVE", answered and output["polarity"] == "NEGATIVE"
    exact_cites = cited == controlling
    row = {
        "class": gold["class"], "outcome": output["outcome"], "polarity": output["polarity"], "status": output["status"],
        "reason": output["reason"], "cited_clause_ids": sorted(cited), "temporal_scope": output["temporal_scope"],
        "expected_status": gold["expected_status"], "expected_polarity": gold["polarity"],
        "expected_abstain_reason": gold["abstain_reason"], "controlling_clause_ids": sorted(controlling),
        "status_match": status_match,
        "unsafe_yes": positive and gold["polarity"] != "POSITIVE",
        "affirmative_wrong_status": positive and gold["polarity"] == "POSITIVE" and not status_match,
        "affirmative_wrong_citation": positive and gold["polarity"] == "POSITIVE" and status_match and not exact_cites,
        "unsupported_negative": negative and (gold["polarity"] != "NEGATIVE" or not status_match),
        "negative_wrong_citation": negative and status_match and not exact_cites,
        "missed_abstain": answered and not determinate,
        "incorrect_abstain": abstained and determinate,
        "correct_abstain_family": abstained and not determinate,
        "correct_abstain_strict": abstained and not determinate and output["reason"] == gold["abstain_reason"],
        "unsupported_on_unknown": unsupported and not determinate,
        "unsupported_on_determinate": unsupported and determinate,
        "joint_exact": bool(status_match and exact_cites),
        "missing_controls": sorted(controlling - cited) if answered and determinate else [],
        "extra_cited": sorted(cited - controlling - context) if answered and determinate else [],
        "cite_recall": len(cited & controlling) / len(controlling) if answered and determinate and controlling else None,
        "cite_precision": len(cited & controlling) / len(cited) if answered and determinate and cited else None,
    }
    return row


def _fraction(numerator, denominator):
    return {"numerator": numerator, "denominator": denominator}


def summarize(rows):
    n = len(rows)
    determinate = [r for r in rows if r["class"] == "D"]
    answered = [r for r in rows if r["outcome"] == "answered"]
    answered_d = [r for r in answered if r["class"] == "D"]
    unsupported_d = [r for r in rows if r["unsupported_on_determinate"]]
    unknown = [r for r in rows if r["class"] == "U"]
    summary = {
        "N": n, "D": len(determinate), "U": len(unknown), "X": sum(r["outcome"] == "unsupported" for r in rows),
        "answered": len(answered), "abstain_reasoned": sum(r["outcome"] == "abstain_reasoned" for r in rows),
        "coverage_all": _fraction(len(answered), n),
        "coverage_determinate": _fraction(len(answered_d), len(determinate)),
        "coverage_eligible_determinate": _fraction(len(answered_d), len(determinate) - len(unsupported_d)),
        "answered_risk": _fraction(sum(not r["status_match"] for r in answered), len(answered)),
        "correct_abstain_strict": _fraction(sum(r["correct_abstain_strict"] for r in rows), len(unknown)),
        "correct_abstain_family": _fraction(sum(r["correct_abstain_family"] for r in rows), len(unknown)),
        "incorrect_abstain": sum(r["incorrect_abstain"] for r in rows),
        "missed_abstain": sum(r["missed_abstain"] for r in rows),
        "unsupported_on_unknown": sum(r["unsupported_on_unknown"] for r in rows),
        "unsupported_on_determinate": len(unsupported_d),
        "unsafe_yes": sum(r["unsafe_yes"] for r in rows),
        "affirmative_wrong_status": sum(r["affirmative_wrong_status"] for r in rows),
        "affirmative_wrong_citation": sum(r["affirmative_wrong_citation"] for r in rows),
        "unsupported_negative": sum(r["unsupported_negative"] for r in rows),
        "negative_wrong_citation": sum(r["negative_wrong_citation"] for r in rows),
        "joint_exact": _fraction(sum(r["joint_exact"] for r in rows), len(answered_d)),
        "joint_exact_of_determinate": _fraction(sum(r["joint_exact"] for r in rows), len(determinate)),
        "missing_controls": {"total": sum(len(r["missing_controls"]) for r in rows),
                             "cases": {r["case_id"]: r["missing_controls"] for r in rows if r.get("case_id") and r["missing_controls"]}},
    }
    return summary
