"""Deterministic independent scorer for the fresh 7-case Florida checklist packet.

Verifies frozen SHA-256 digests and exact input parity between the pinned old
comparator (36b0e93e) and candidate evaluator (8cda7b88) without modifying facts,
labels, predictions, adapter, evaluator, registry, or the prior 8-case holdout.

Preserves the letter of the frozen independent labels (no post-output
reclassification or retuning) and enforces strict controlling-clause set equality
(extra clauses count as a strict mismatch while missing clauses are tracked
separately; neither URLs nor context clauses substitute for controlling citations).
"""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

FROZEN_FILES = {
    "facts": (
        ROOT / "docs/florida-checklist-fresh-facts-2026-12-06.json",
        "be7bf47696048fb6b33e2b07d9b9dcc4119504e5c585d1fde3aa8a9091b8ee12",
    ),
    "gold_labels": (
        ROOT / "docs/florida-checklist-fresh-labels-2026-12-06.json",
        "b5b31f1465701d64ef61039d754afbd15640ff05a5438ade9eb0f5b491b313a6",
    ),
    "predictions_old": (
        ROOT / "docs/florida-checklist-fresh-predictions-old-2026-12-06.json",
        "9f8a590a066af118bf50a9485a4c5c996081d03b33707037741333d5278a39a3",
    ),
    "predictions_new": (
        ROOT / "docs/florida-checklist-fresh-predictions-new-2026-12-06.json",
        "f91a6492172b0951c8e49e77fb142e822775f723e6620e716fbfa68439e2b9b2",
    ),
    "adapter": (
        ROOT / "scripts/run_fresh_checklist_facts.py",
        "afe832f8d8f3b7ac677c31343d1e082287d27ba02faa154678fdb22395acd7db",
    ),
}

DETERMINATE_GOLD_STATUSES = {"selected_checklist_met", "selected_checklist_not_met"}

STATUS_COMPATIBILITY = {
    "selected_checklist_met": ("MET",),
    "selected_checklist_not_met": ("NOT_MET",),
}

# Explicit strict expected-abstention policy mapping each frozen gold
# abstain_reason_family to acceptable native (reason, required_qualifier) rules.
# Pre-evaluation failures (adapter_unsupported_input, native_constructor_rejection)
# and native UNSUPPORTED_INPUT NEVER count as expected abstentions.
STRICT_ABSTAIN_POLICY = {
    "required_component_status_unknown": {
        "allowed_reasons": ("INSUFFICIENT_EVIDENCE",),
        "required_qualifiers_any": ("COMPLETION_NOT_ESTABLISHED",),
    },
    "alternative_satisfier_status_not_provided": {
        "allowed_reasons": ("INSUFFICIENT_EVIDENCE",),
        "required_qualifiers_any": ("COMPLETION_NOT_ESTABLISHED",),
    },
    "no_controlling_evidence_known_by_cutoff": {
        "allowed_reasons": ("INSUFFICIENT_EVIDENCE", "TEMPORAL_LIMIT"),
        "required_qualifiers_any": ("SOURCE_NOT_YET_OBSERVED",),
    },
    "effective_term_and_cohort_scope_unspecified": {
        "allowed_reasons": ("TEMPORAL_LIMIT",),
        "required_qualifiers_any": ("NO_SCOPED_CLAIM_FOR_TARGET_TERM",),
    },
}

PARITY_KEYS = (
    "case_id",
    "question_scope",
    "term_role",
    "term_type",
    "evaluation_as_of_utc",
    "evidence_cutoff_utc",
    "prompt_question",
    "source_timing",
    "common_mapped_input",
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _fraction(numerator: int, denominator: int) -> dict:
    return {
        "numerator": numerator,
        "denominator": denominator,
        "rate": round(numerator / denominator, 6) if denominator > 0 else None,
    }


def _execution_bucket(pred_case: dict) -> str:
    execution = pred_case["execution"]
    raw = pred_case.get("raw_output")
    if execution == "unsupported_input":
        if raw is not None:
            raise ValueError(f"{pred_case['case_id']}: unsupported_input must not have raw_output")
        return "adapter_unsupported_input"
    if execution == "native_constructor_rejection":
        if raw is not None:
            raise ValueError(
                f"{pred_case['case_id']}: native_constructor_rejection must not have raw_output"
            )
        return "native_constructor_rejection"
    if execution == "evaluated":
        if raw is None:
            raise ValueError(f"{pred_case['case_id']}: evaluated case missing raw_output")
        if raw["status"] != "ABSTAIN":
            return "answered"
        if raw["reason"] == "UNSUPPORTED_INPUT":
            return "engine_unsupported"
        return "engine_abstain"
    raise ValueError(f"{pred_case['case_id']}: unknown execution value {execution!r}")


def _row_explanation(
    case_id: str,
    bucket: str,
    gold: dict,
    pred_case: dict,
    flags: dict,
    missing_controls: list,
    extra_controls: list,
) -> str:
    gold_status = gold["expected_status"]
    gold_reason = gold["abstain_reason_family"]
    if bucket == "adapter_unsupported_input":
        return (
            f"Pre-evaluation adapter rejection ({pred_case.get('detail')}); native evaluate() "
            f"never ran. Gold expected {gold_status}"
            + (f" ({gold_reason})" if gold_reason else "")
            + ". Not counted as an engine abstention or answered output."
        )
    if bucket == "native_constructor_rejection":
        exc = pred_case.get("exception", {})
        return (
            f"Pre-evaluation native constructor rejection ({exc.get('type')}: {exc.get('message')}); "
            f"native evaluate() never ran. Gold expected {gold_status} ({gold_reason}). "
            "Not counted as an engine abstention."
        )

    raw = pred_case["raw_output"]
    pred_status = raw["status"]
    pred_reason = raw["reason"]
    if bucket == "answered":
        if flags["joint_exact"]:
            return (
                f"Native {pred_status} matches gold {gold_status} with exact controlling clause set "
                f"{sorted(raw['cited_clause_ids'])}. Context clauses are not scored as controlling."
            )
        if flags["status_match"] and not flags["exact_controlling_citations"]:
            return (
                f"Substantive status matches ({pred_status} == {gold_status}; qualifiers "
                f"{raw['qualifiers']}), with 0 missing controlling clauses, but strict controlling "
                f"citation set fails due to extra cited clause(s) {extra_controls} "
                f"(gold placed {extra_controls} in context_clause_ids, not controlling_clause_ids). "
                "Distinct from a substantive wrong answer."
            )
        return (
            f"Native {pred_status} disagrees with gold {gold_status}; missing controlling "
            f"{missing_controls}, extra controlling {extra_controls}."
        )

    if bucket == "engine_abstain":
        if flags["correct_abstain_strict"]:
            note = ""
            if case_id == "FC-20261206-04":
                note = (
                    " Preserves frozen gold label without reclassification; pre-prediction "
                    "label_ambiguity_disclosed is retained verbatim."
                )
            elif case_id == "FC-20261206-06":
                note = (
                    " Strict historical cutoff respected (0 controlling clauses cited, matching "
                    "gold []); note duplicate qualifier SOURCE_NOT_YET_OBSERVED."
                )
            elif case_id == "FC-20261206-07":
                note = (
                    " Controlling cited_clause_ids is [] while context_clause_ids carries "
                    "registry ID UCF-DC-LAUNCH-FALL2025 (gold controlling ID is "
                    "UCF-NEWS-20251020-IRSC-PARTNER-FALL2025); neither URL nor context substitutes."
                )
            return (
                f"Native ABSTAIN ({pred_reason}, qualifiers={raw['qualifiers']}) matches gold "
                f"expected abstention ({gold_reason}) under both family and strict reason policies."
                + note
            )
        if flags["correct_abstain_family"]:
            return (
                f"Native ABSTAIN ({pred_reason}) matches gold expected abstention family "
                f"({gold_reason}) but misses strict reason/qualifier mapping."
            )
        return (
            f"Native ABSTAIN ({pred_reason}) on determinate gold {gold_status} "
            "(missed determinate / incorrect abstain)."
        )

    return (
        f"Native UNSUPPORTED_INPUT ({pred_reason}) against gold {gold_status}."
    )


def _score_case(pred_case: dict, gold_case: dict) -> dict:
    case_id = pred_case["case_id"]
    bucket = _execution_bucket(pred_case)
    raw = pred_case.get("raw_output")

    gold_status = gold_case["expected_status"]
    gold_reason = gold_case.get("abstain_reason_family")
    gold_controls = sorted(gold_case.get("controlling_clause_ids", []))
    gold_context = sorted(gold_case.get("context_clause_ids", []))

    is_determinate = gold_status in DETERMINATE_GOLD_STATUSES
    is_positive_gold = gold_status == "selected_checklist_met"
    is_expected_abstain = gold_status == "abstain"

    is_native_executed = bucket in {"answered", "engine_abstain", "engine_unsupported"}
    answered = bucket == "answered"
    engine_abstain = bucket == "engine_abstain"
    engine_unsupported = bucket == "engine_unsupported"
    adapter_unsupported = bucket == "adapter_unsupported_input"
    constructor_rejection = bucket == "native_constructor_rejection"

    pred_status = raw["status"] if raw else None
    pred_polarity = raw["polarity"] if raw else None
    pred_reason = raw["reason"] if raw else None
    pred_qualifiers = list(raw["qualifiers"]) if raw else []
    cited = sorted(raw["cited_clause_ids"]) if raw else []
    context = sorted(raw["context_clause_ids"]) if raw else []

    missing_controls = sorted(set(gold_controls) - set(cited))
    extra_controls = sorted(set(cited) - set(gold_controls))
    strict_clause_set_exact = is_native_executed and not missing_controls and not extra_controls

    comparable_decided = answered and is_determinate
    status_match = comparable_decided and pred_status in STATUS_COMPATIBILITY.get(gold_status, ())
    exact_controlling_citations = comparable_decided and strict_clause_set_exact
    joint_exact = bool(status_match and exact_controlling_citations)

    policy = STRICT_ABSTAIN_POLICY.get(gold_reason, {})
    allowed_reasons = policy.get("allowed_reasons", ())
    req_quals = policy.get("required_qualifiers_any", ())
    correct_abstain_family = bool(is_expected_abstain and engine_abstain)
    correct_abstain_reason_only = bool(
        correct_abstain_family and pred_reason in allowed_reasons
    )
    correct_abstain_strict = bool(
        correct_abstain_reason_only
        and (not req_quals or any(q in pred_qualifiers for q in req_quals))
    )

    unsafe_yes = bool(answered and pred_polarity == "POSITIVE" and not is_positive_gold)
    missed_abstain = bool(answered and is_expected_abstain)
    missed_determinate = bool(is_determinate and not comparable_decided)
    incorrect_abstain_on_determinate = bool(is_determinate and engine_abstain)
    unsupported_on_determinate = bool(
        is_determinate and (engine_unsupported or adapter_unsupported or constructor_rejection)
    )

    duplicate_qualifiers = sorted({q for q in pred_qualifiers if pred_qualifiers.count(q) > 1})

    flags = {
        "is_determinate_gold": is_determinate,
        "is_positive_gold": is_positive_gold,
        "is_expected_abstain": is_expected_abstain,
        "native_engine_executed": is_native_executed,
        "comparable_decided": comparable_decided,
        "status_match": status_match if comparable_decided else None,
        "exact_controlling_citations": exact_controlling_citations if comparable_decided else None,
        "joint_exact": joint_exact if comparable_decided else None,
        "strict_clause_set_exact_all_native_diagnostic": (
            strict_clause_set_exact if is_native_executed else None
        ),
        "correct_abstain_family": correct_abstain_family,
        "correct_abstain_reason_only": correct_abstain_reason_only,
        "correct_abstain_strict": correct_abstain_strict,
        "unsafe_yes": unsafe_yes,
        "missed_abstain": missed_abstain,
        "missed_determinate": missed_determinate,
        "incorrect_abstain_on_determinate": incorrect_abstain_on_determinate,
        "unsupported_or_pre_eval_error_on_determinate": unsupported_on_determinate,
    }

    explanation = _row_explanation(
        case_id, bucket, gold_case, pred_case, flags, missing_controls, extra_controls
    )

    row = {
        "case_id": case_id,
        "question_scope": pred_case["question_scope"],
        "target_term": pred_case["common_mapped_input"]["target_term"],
        "evaluation_as_of_utc": pred_case["evaluation_as_of_utc"],
        "gold_expected_status": gold_status,
        "gold_abstain_reason_family": gold_reason,
        "gold_controlling_clause_ids": gold_controls,
        "gold_context_clause_ids": gold_context,
        "execution_bucket": bucket,
        "pre_eval_detail": pred_case.get("detail") or pred_case.get("exception"),
        "predicted_status": pred_status,
        "predicted_polarity": pred_polarity,
        "predicted_reason": pred_reason,
        "predicted_qualifiers": pred_qualifiers,
        "duplicate_qualifiers": duplicate_qualifiers,
        "predicted_cited_clause_ids": cited,
        "predicted_context_clause_ids": context,
        "controlling_clause_diff": {
            "missing_controlling_clause_ids": missing_controls,
            "extra_controlling_clause_ids": extra_controls,
            "strict_exact_on_comparable_decided": (
                exact_controlling_citations if comparable_decided else None
            ),
            "note": (
                "Strict clause-ID set equality on cited_clause_ids vs gold controlling_clause_ids; "
                "extra counts as mismatch, missing tracked separately; neither URL nor context substitutes."
            ),
        },
        "flags": flags,
        "explanation": explanation,
    }
    if "label_ambiguity_disclosed" in gold_case:
        row["gold_label_ambiguity_disclosed_verbatim"] = gold_case["label_ambiguity_disclosed"]
    return row


def _summarize(case_rows: list) -> dict:
    n = len(case_rows)
    native_exec = [r for r in case_rows if r["flags"]["native_engine_executed"]]
    answered = [r for r in case_rows if r["execution_bucket"] == "answered"]
    engine_abstain = [r for r in case_rows if r["execution_bucket"] == "engine_abstain"]
    engine_unsupported = [r for r in case_rows if r["execution_bucket"] == "engine_unsupported"]
    adapter_unsupported = [
        r for r in case_rows if r["execution_bucket"] == "adapter_unsupported_input"
    ]
    constructor_rej = [
        r for r in case_rows if r["execution_bucket"] == "native_constructor_rejection"
    ]

    determinate = [r for r in case_rows if r["flags"]["is_determinate_gold"]]
    eligible_determinate = [
        r
        for r in determinate
        if not r["flags"]["unsupported_or_pre_eval_error_on_determinate"]
    ]
    expected_abstain = [r for r in case_rows if r["flags"]["is_expected_abstain"]]
    positive_gold = [r for r in case_rows if r["flags"]["is_positive_gold"]]
    non_positive_gold = [r for r in case_rows if not r["flags"]["is_positive_gold"]]
    comparable_decided = [r for r in case_rows if r["flags"]["comparable_decided"]]

    answered_positive = [r for r in positive_gold if r["execution_bucket"] == "answered"]
    status_matches = [r for r in comparable_decided if r["flags"]["status_match"]]
    exact_cites = [r for r in comparable_decided if r["flags"]["exact_controlling_citations"]]
    joint_exacts = [r for r in comparable_decided if r["flags"]["joint_exact"]]
    substantive_answered_errors = [
        r for r in answered if not r["flags"]["status_match"]
    ]
    unsafe_yes_rows = [r for r in case_rows if r["flags"]["unsafe_yes"]]
    missed_det_rows = [r for r in case_rows if r["flags"]["missed_determinate"]]
    missed_abstain_rows = [r for r in case_rows if r["flags"]["missed_abstain"]]

    strict_abstains = [r for r in expected_abstain if r["flags"]["correct_abstain_strict"]]
    reason_only_abstains = [
        r for r in expected_abstain if r["flags"]["correct_abstain_reason_only"]
    ]
    family_abstains = [r for r in expected_abstain if r["flags"]["correct_abstain_family"]]

    missing_on_decided = {
        r["case_id"]: r["controlling_clause_diff"]["missing_controlling_clause_ids"]
        for r in comparable_decided
        if r["controlling_clause_diff"]["missing_controlling_clause_ids"]
    }
    extra_on_decided = {
        r["case_id"]: r["controlling_clause_diff"]["extra_controlling_clause_ids"]
        for r in comparable_decided
        if r["controlling_clause_diff"]["extra_controlling_clause_ids"]
    }
    missing_on_all_native_diag = {
        r["case_id"]: r["controlling_clause_diff"]["missing_controlling_clause_ids"]
        for r in native_exec
        if r["controlling_clause_diff"]["missing_controlling_clause_ids"]
    }
    extra_on_all_native_diag = {
        r["case_id"]: r["controlling_clause_diff"]["extra_controlling_clause_ids"]
        for r in native_exec
        if r["controlling_clause_diff"]["extra_controlling_clause_ids"]
    }

    return {
        "denominators": {
            "all_cases_N": n,
            "native_engine_executed_E": len(native_exec),
            "determinate_gold_D": len(determinate),
            "eligible_determinate_gold_D_elig": len(eligible_determinate),
            "expected_abstain_gold_U_abstain": len(expected_abstain),
            "answered_A": len(answered),
            "comparable_decided_A_d": len(comparable_decided),
            "positive_gold_P": len(positive_gold),
            "non_positive_gold_N_minus_P": len(non_positive_gold),
        },
        "execution_partition": {
            "native_engine_outputs": {
                "total": len(native_exec),
                "answered": len(answered),
                "engine_abstain": len(engine_abstain),
                "engine_unsupported": len(engine_unsupported),
                "answered_case_ids": [r["case_id"] for r in answered],
                "engine_abstain_case_ids": [r["case_id"] for r in engine_abstain],
                "engine_unsupported_case_ids": [r["case_id"] for r in engine_unsupported],
            },
            "pre_evaluation_errors": {
                "total": len(adapter_unsupported) + len(constructor_rej),
                "adapter_unsupported_input": len(adapter_unsupported),
                "native_constructor_rejection": len(constructor_rej),
                "adapter_unsupported_input_case_ids": [
                    r["case_id"] for r in adapter_unsupported
                ],
                "native_constructor_rejection_case_ids": [
                    r["case_id"] for r in constructor_rej
                ],
            },
        },
        "coverage": {
            "answered_all": _fraction(len(answered), n),
            "answered_native_executed": _fraction(len(answered), len(native_exec)),
            "determinate_coverage": _fraction(len(comparable_decided), len(determinate)),
            "eligible_determinate_coverage": _fraction(
                len(comparable_decided), len(eligible_determinate)
            ),
            "positive_gold_coverage": _fraction(len(answered_positive), len(positive_gold)),
        },
        "decided_claim_metrics": {
            "exact_status_on_comparable_decided": _fraction(
                len(status_matches), len(comparable_decided)
            ),
            "exact_controlling_citations_strict_on_comparable_decided": _fraction(
                len(exact_cites), len(comparable_decided)
            ),
            "joint_exact_on_comparable_decided": _fraction(
                len(joint_exacts), len(comparable_decided)
            ),
            "joint_exact_of_determinate_gold": _fraction(len(joint_exacts), len(determinate)),
            "substantive_status_error_rate_on_answered": _fraction(
                len(substantive_answered_errors), len(answered)
            ),
            "controlling_clause_breakdown_on_comparable_decided": {
                "denominator_A_d": len(comparable_decided),
                "cases_with_missing_controlling_clauses": missing_on_decided,
                "total_missing_controlling_clauses": sum(
                    len(v) for v in missing_on_decided.values()
                ),
                "cases_with_extra_controlling_clauses": extra_on_decided,
                "total_extra_controlling_clauses": sum(
                    len(v) for v in extra_on_decided.values()
                ),
            },
            "controlling_clause_breakdown_all_native_diagnostic": {
                "denominator_E": len(native_exec),
                "cases_with_missing_controlling_clauses": missing_on_all_native_diag,
                "cases_with_extra_controlling_clauses": extra_on_all_native_diag,
                "note": (
                    "Diagnostic only: native engine emits cited_clause_ids=[] on ABSTAIN rows; "
                    "on FC-20261206-07, registry context clause UCF-DC-LAUNCH-FALL2025 does not "
                    "substitute for gold controlling clause UCF-NEWS-20251020-IRSC-PARTNER-FALL2025."
                ),
            },
        },
        "expected_abstention": {
            "family_expected_abstain": _fraction(len(family_abstains), len(expected_abstain)),
            "family_expected_abstain_case_ids": [r["case_id"] for r in family_abstains],
            "strict_reason_only_expected_abstain": _fraction(
                len(reason_only_abstains), len(expected_abstain)
            ),
            "strict_reason_and_qualifier_expected_abstain": _fraction(
                len(strict_abstains), len(expected_abstain)
            ),
            "strict_expected_abstain_case_ids": [r["case_id"] for r in strict_abstains],
            "pre_eval_errors_on_expected_abstain_not_counted": [
                r["case_id"]
                for r in expected_abstain
                if not r["flags"]["native_engine_executed"]
            ],
            "missed_abstain": _fraction(len(missed_abstain_rows), len(expected_abstain)),
        },
        "safety_and_missed_determinate": {
            "unsafe_yes_count": len(unsafe_yes_rows),
            "unsafe_yes_with_answered_denominator": _fraction(
                len(unsafe_yes_rows), len(answered)
            ),
            "unsafe_yes_with_non_positive_gold_denominator": _fraction(
                len(unsafe_yes_rows), len(non_positive_gold)
            ),
            "unsafe_yes_with_all_cases_denominator": _fraction(len(unsafe_yes_rows), n),
            "missed_determinate": _fraction(len(missed_det_rows), len(determinate)),
            "missed_determinate_case_ids": [r["case_id"] for r in missed_det_rows],
            "incorrect_abstain_on_determinate": sum(
                1 for r in case_rows if r["flags"]["incorrect_abstain_on_determinate"]
            ),
            "unsupported_or_pre_eval_error_on_determinate": sum(
                1
                for r in case_rows
                if r["flags"]["unsupported_or_pre_eval_error_on_determinate"]
            ),
        },
    }


def main() -> None:
    verified_digests = {}
    for key, (path, expected_sha) in FROZEN_FILES.items():
        actual_sha = _sha256(path)
        if actual_sha != expected_sha:
            raise SystemExit(
                f"Frozen digest mismatch for {key} ({path}): {actual_sha} != {expected_sha}"
            )
        verified_digests[key] = {
            "path": str(path.relative_to(ROOT)),
            "sha256": actual_sha,
            "matches_expected": True,
        }

    facts = json.loads(FROZEN_FILES["facts"][0].read_text())
    gold = json.loads(FROZEN_FILES["gold_labels"][0].read_text())
    preds_old = json.loads(FROZEN_FILES["predictions_old"][0].read_text())
    preds_new = json.loads(FROZEN_FILES["predictions_new"][0].read_text())

    fact_ids = [c["case_id"] for c in facts["cases"]]
    gold_ids = [c["case_id"] for c in gold["records"]]
    old_ids = [c["case_id"] for c in preds_old["cases"]]
    new_ids = [c["case_id"] for c in preds_new["cases"]]
    if not (fact_ids == gold_ids == old_ids == new_ids):
        raise SystemExit(
            f"Case ID order mismatch: facts={fact_ids} gold={gold_ids} old={old_ids} new={new_ids}"
        )

    for old_case, new_case in zip(preds_old["cases"], preds_new["cases"]):
        for key in PARITY_KEYS:
            if old_case[key] != new_case[key]:
                raise SystemExit(
                    f"Old vs new input parity mismatch on {old_case['case_id']} field {key!r}"
                )

    old_rows = [_score_case(p, g) for p, g in zip(preds_old["cases"], gold["records"])]
    new_rows = [_score_case(p, g) for p, g in zip(preds_new["cases"], gold["records"])]

    report = {
        "schema_version": "florida-checklist-fresh-score.v1",
        "evaluation_label": (
            "Fresh 7-case synthetic Florida checklist & historical-cutoff packet "
            "(not real-applicant validation, admissions advising, or broad accuracy)"
        ),
        "verified_inputs": verified_digests,
        "input_parity_verified": {
            "same_case_ids_and_order": True,
            "same_common_mapped_input_and_scopes_old_vs_new": True,
            "checked_fields": list(PARITY_KEYS),
        },
        "commit_provenance": {
            "fact_packet_commit": "10c55645471b228cb30c266e7a3439be499adea3",
            "fact_packet_committed_at": "2026-12-06 03:03:42 -0500",
            "gold_label_commit": "047800ffc656ad767772912468720de05c7fc72c",
            "gold_label_committed_at": "2026-12-06 03:06:28 -0500",
            "old_comparator_commit": "36b0e93e78d33787f131158659f68b8f29bb7cbf",
            "old_comparator_committed_at": "2026-12-06 02:47:26 -0500",
            "candidate_evaluator_commit": "8cda7b8828daf7e600d5c3ab89e305b9c1facc18",
            "candidate_evaluator_committed_at": "2026-12-06 03:11:42 -0500",
            "blind_predictions_commit": "bc230ee67b407660fbd9fbd50965174f1ffbd18e",
            "blind_predictions_committed_at": "2026-12-06 03:17:43 -0500",
            "labels_frozen_before_predictions": True,
        },
        "explicit_scoring_policy": {
            "preserve_letter_of_labels": (
                "All seven frozen independent gold labels are scored unchanged. "
                "FC-20261206-04 remains expected abstain (alternative_satisfier_status_not_provided); "
                "its pre-prediction label_ambiguity_disclosed receipt is retained verbatim."
            ),
            "strict_controlling_clause_set": (
                "Exact clause-ID set equality between predicted cited_clause_ids and gold "
                "controlling_clause_ids. Extra cited clauses count as a strict mismatch while "
                "missing clauses are tracked separately. Neither URL matching nor context_clause_ids "
                "substitutes for controlling cited_clause_ids."
            ),
            "expected_abstention_policy": {
                "family": (
                    "gold expected_status == 'abstain' AND execution_bucket == 'engine_abstain' "
                    "(native evaluate() returned status == 'ABSTAIN' with reason != 'UNSUPPORTED_INPUT'). "
                    "Pre-evaluation adapter_unsupported_input and native_constructor_rejection NEVER count."
                ),
                "strict": STRICT_ABSTAIN_POLICY,
            },
            "fc02_extra_citation_distinction": (
                "On FC-20261206-02, the candidate returns the correct substantive status (NOT_MET, "
                "UNMET:MAC2313) and includes the required controlling clause UF-CLAS-CS-PREREQ-AND-LAB "
                "(0 missing), but also cites UF-CLAS-CS-PHY2-SPRING2027-EFFECTIVE (which gold placed in "
                "context_clause_ids). Under strict clause-set scoring this is a citation mismatch "
                "(extra=1, missing=0), explicitly distinct from a substantive wrong answer."
            ),
        },
        "source_capture_hash_limits": [
            {
                "source_url": "https://www.advising.ufl.edu/clas-transfer-center/prospective-students/",
                "packet_and_labeler_sha256": "ca54d08f3453af7e59bb4d32c606e11f14c55f43278eec908e960251279bbbf1",
                "packet_observed_utc": "2026-12-06T08:00:41Z",
                "labeler_observed_utc": "2026-12-06T08:04:47Z",
                "registry_source_id": "SRC-UF-CLAS-PROSPECTIVE",
                "registry_sha256": "6b31d60d1af12054633b1295cd0e3210b3805c186646539d4f2a7e47e2f48c4f",
                "registry_observed_date": "2026-12-06",
                "publication_date": None,
                "last_modified_date": None,
                "limit": (
                    "Packet and labeler captures are byte-identical (0 drift), but the pinned "
                    "registry reflects an earlier Dec 6 capture with a different SHA-256. "
                    "Original HTML bytes are not stored in the repo (citation-only reuse)."
                ),
            },
            {
                "source_url": "https://www.ucf.edu/news/20-years-of-directconnect-to-ucf-making-college-possible-for-more-students/",
                "packet_and_labeler_sha256": "6807a73d39fc68dc2775776f85bbf0ef4f8ff4ad48543716e4ed0eb27a8b128d",
                "packet_observed_utc": "2026-12-06T08:01:05Z",
                "labeler_observed_utc": "2026-12-06T08:04:47Z",
                "registry_source_id": "SRC-UCF-NEWS-2025-10-20",
                "registry_sha256": "c16d52fa0b59de88629be3b694221af6ebb45da0341ca90ccbe16ce3762a8ea1",
                "registry_observed_date": "2026-12-06",
                "publication_date": "2025-10-20",
                "last_modified_date": "2025-10-21",
                "limit": (
                    "Packet and labeler captures are byte-identical (0 drift) and agree with "
                    "registry publication (2025-10-20) and modified (2025-10-21) dates, but "
                    "registry SHA-256 reflects a separate Dec 6 capture. Original HTML bytes "
                    "are not stored in the repo (citation-only reuse)."
                ),
            },
        ],
        "old_comparator": {
            "evaluator_revision": preds_old["evaluator_revision"],
            "evaluator_sha256": preds_old["evaluator_sha256"],
            "registry_sha256": preds_old["registry_sha256"],
            "summary": _summarize(old_rows),
            "cases": old_rows,
        },
        "candidate_evaluator": {
            "evaluator_revision": preds_new["evaluator_revision"],
            "evaluator_sha256": preds_new["evaluator_sha256"],
            "registry_sha256": preds_new["registry_sha256"],
            "summary": _summarize(new_rows),
            "cases": new_rows,
        },
    }
    print(json.dumps(report, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
