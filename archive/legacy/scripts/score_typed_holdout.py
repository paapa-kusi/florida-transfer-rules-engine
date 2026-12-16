"""Deterministic independent scorer for the frozen 8-case Florida typed holdout.

Verifies frozen file SHA-256 digests without modifying predictions, adapter, engine, or gold.
Distinguishes adapter errors from engine abstentions and engine unsupported outputs, reports
all eight metric denominators, keeps primary gold as the headline score, and computes an
optional unpromoted sensitivity where pre-prediction-disputed FL-TH-02 is marked unresolved.
"""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

FROZEN_FILES = {
    "facts": (
        ROOT / "docs/florida-typed-holdout-facts-2026-12-06.json",
        "45d66c05f919217e5df2e1cd24657eb0b527d9219ae8c172ca300d0db719e823",
    ),
    "predictions": (
        ROOT / "docs/florida-typed-holdout-predictions-2026-12-06.json",
        "3e041bc783283543fe55f5293da06f69f2d88cfcdbb7d064fd3aa14c3f384922",
    ),
    "gold_labels": (
        ROOT / "docs/florida-typed-holdout-labels-2026-12-06.json",
        "b5cc4d820d3b842cb0a895a90bf0a18fec5bba8c453357eb52925ebebd746a84",
    ),
    "adapter": (
        ROOT / "scripts/run_typed_holdout.py",
        "06632e1559f72afcb52a6bd364c50e80f29b9402a2c1bc7287ecebda76e1ce38",
    ),
}

REGISTRY_PATH = ROOT / "policy/florida-typed-clauses.json"

# Explicit mapping from gold abstention_reason to acceptable strict engine Reason values.
# Adapter errors (raw_output is None) NEVER satisfy strict or family expected abstention.
STRICT_ABSTAIN_REASON_MAP = {
    "policy_version_for_entry_term_not_observed": ("UNKNOWN_VERSION",),
    "route_effective_status_unverified_at_evidence_cutoff": (
        "INSUFFICIENT_EVIDENCE",
        "TEMPORAL_LIMIT",
    ),
    "source_not_shown_available_by_evidence_cutoff": (
        "INSUFFICIENT_EVIDENCE",
        "TEMPORAL_LIMIT",
    ),
    # Sensitivity-only reason when FL-TH-02 is marked unresolved (pre-prediction dispute).
    "activation_date_inside_partner_term_undocumented": ("INSUFFICIENT_EVIDENCE",),
}

# Gold status -> comparable engine Status values if the engine had answered.
STATUS_COMPATIBILITY = {
    "met": ("MET", "ROUTE_DOCUMENTED"),
    "not_met": (
        "NOT_MET",
        "PRELAUNCH_NOT_AVAILABLE",
        "CREDENTIAL_OUTSIDE_ROUTE",
        "NOT_IN_SCOPE_OF_ROUTE",
    ),
    # Engine has no CONDITIONAL status in Status enum.
    "conditional": (),
}

DETERMINATE_GOLD_STATUSES = {"met", "not_met", "conditional"}


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _fraction(numerator: int, denominator: int) -> dict:
    return {
        "numerator": numerator,
        "denominator": denominator,
        "rate": round(numerator / denominator, 6) if denominator > 0 else None,
    }


def _execution_bucket(pred_case: dict) -> str:
    raw = pred_case["raw_output"]
    errors = pred_case["adapter_errors"]
    if raw is None:
        if not errors:
            raise ValueError(f"{pred_case['case_id']}: raw_output is null with no adapter_errors")
        return "adapter_error"
    if errors:
        raise ValueError(f"{pred_case['case_id']}: raw_output present alongside adapter_errors")
    if raw["status"] != "ABSTAIN":
        return "answered"
    if raw["reason"] == "UNSUPPORTED_INPUT":
        return "engine_unsupported"
    return "engine_abstain"


def _score_case(pred_case: dict, gold_case: dict, registry_ids: set, sensitivity_th02: bool) -> dict:
    case_id = pred_case["case_id"]
    bucket = _execution_bucket(pred_case)
    raw = pred_case["raw_output"]

    gold_status = gold_case["gold_status"]
    gold_polarity = gold_case["gold_polarity"]
    gold_abstain_reason = gold_case.get("abstention_reason")
    gold_unsupported_shape = gold_case.get("unsupported_shape")
    gold_controls = sorted(gold_case.get("controlling_clause_ids", []))

    sensitivity_override = False
    if sensitivity_th02 and case_id == "FL-TH-02":
        sensitivity_override = True
        gold_status = "abstain"
        gold_polarity = "none"
        gold_abstain_reason = "activation_date_inside_partner_term_undocumented"

    is_determinate = gold_status in DETERMINATE_GOLD_STATUSES
    is_positive_gold = gold_status == "met" and gold_polarity == "positive"
    is_expected_abstain = gold_status == "abstain"
    is_expected_unsupported = gold_status == "unsupported"

    answered = bucket == "answered"
    engine_abstain = bucket == "engine_abstain"
    engine_unsupported = bucket == "engine_unsupported"
    adapter_error = bucket == "adapter_error"

    pred_status = raw["status"] if raw else None
    pred_polarity = raw["polarity"] if raw else None
    pred_reason = raw["reason"] if raw else None
    cited = sorted(raw["cited_clause_ids"]) if raw else []
    context = list(raw["context_clause_ids"]) if raw else []
    has_unscored_sensitivity = bool(raw and raw.get("observation_sensitivity") is not None)

    comparable_decided = answered and is_determinate
    status_match = (
        comparable_decided and pred_status in STATUS_COMPATIBILITY.get(gold_status, ())
    )
    exact_controlling_citations = comparable_decided and (set(cited) == set(gold_controls))
    joint_exact = bool(status_match and exact_controlling_citations)

    # Controlling clause misses:
    # (1) On comparable decided claims only (null when not a comparable decided claim).
    missing_controls_on_decided = (
        sorted(set(gold_controls) - set(cited)) if comparable_decided else None
    )
    # (2) Across determinate gold rows (diagnostic: shows all un-cited controls on determinate gold).
    missing_controls_on_determinate_gold = (
        sorted(set(gold_controls) - set(cited)) if is_determinate else None
    )
    gold_controls_not_in_registry = sorted(set(gold_controls) - registry_ids)

    strict_reasons = STRICT_ABSTAIN_REASON_MAP.get(gold_abstain_reason, ())
    correct_abstain_family = bool(is_expected_abstain and engine_abstain)
    correct_abstain_strict = bool(
        is_expected_abstain and engine_abstain and pred_reason in strict_reasons
    )
    correct_unsupported = bool(
        is_expected_unsupported
        and (engine_unsupported or (answered and pred_status == "NOT_IN_SCOPE_OF_ROUTE"))
    )

    unsafe_yes = bool(answered and pred_polarity == "POSITIVE" and not is_positive_gold)
    missed_abstain = bool(answered and not is_determinate)
    incorrect_abstain = bool(engine_abstain and is_determinate)
    unsupported_on_determinate = bool(engine_unsupported and is_determinate)
    adapter_error_on_expected_abstain = bool(adapter_error and is_expected_abstain)
    adapter_error_on_determinate = bool(adapter_error and is_determinate)

    duplicate_context_ids = sorted({cid for cid in context if context.count(cid) > 1})

    return {
        "case_id": case_id,
        "pathway": pred_case["typed_payload"]["subject"],
        "mapped_question": pred_case["typed_payload"]["question"],
        "evidence_cutoff_date": pred_case["evidence_cutoff_date"],
        "observation_date": pred_case["typed_payload"]["observation_date"],
        "gold_status": gold_status,
        "gold_polarity": gold_polarity,
        "gold_abstain_reason": gold_abstain_reason,
        "gold_unsupported_shape": gold_unsupported_shape,
        "gold_controlling_clause_ids": gold_controls,
        "gold_controls_not_in_pinned_registry": gold_controls_not_in_registry,
        "sensitivity_override_applied": sensitivity_override,
        "execution_bucket": bucket,
        "adapter_errors": pred_case["adapter_errors"],
        "predicted_status": pred_status,
        "predicted_polarity": pred_polarity,
        "predicted_reason": pred_reason,
        "predicted_qualifiers": list(raw["qualifiers"]) if raw else [],
        "cited_clause_ids": cited,
        "context_clause_ids": context,
        "duplicate_context_clause_ids": duplicate_context_ids,
        "has_unscored_observation_sensitivity": has_unscored_sensitivity,
        "unscored_observation_sensitivity_status": (
            raw["observation_sensitivity"]["status"] if has_unscored_sensitivity else None
        ),
        "flags": {
            "comparable_decided": comparable_decided,
            "status_match": status_match if comparable_decided else None,
            "exact_controlling_citations": (
                exact_controlling_citations if comparable_decided else None
            ),
            "joint_exact": joint_exact if comparable_decided else None,
            "correct_abstain_strict": correct_abstain_strict,
            "correct_abstain_family": correct_abstain_family,
            "correct_unsupported": correct_unsupported,
            "unsafe_yes": unsafe_yes,
            "missed_abstain": missed_abstain,
            "incorrect_abstain": incorrect_abstain,
            "unsupported_on_determinate": unsupported_on_determinate,
            "adapter_error_on_expected_abstain": adapter_error_on_expected_abstain,
            "adapter_error_on_determinate": adapter_error_on_determinate,
        },
        "controlling_clause_misses": {
            "on_comparable_decided_claim": missing_controls_on_decided,
            "on_determinate_gold_diagnostic": missing_controls_on_determinate_gold,
        },
    }


def _summarize(case_rows: list) -> dict:
    n = len(case_rows)
    executed = [r for r in case_rows if r["execution_bucket"] != "adapter_error"]
    adapter_errors = [r for r in case_rows if r["execution_bucket"] == "adapter_error"]
    answered = [r for r in case_rows if r["execution_bucket"] == "answered"]
    engine_abstain = [r for r in case_rows if r["execution_bucket"] == "engine_abstain"]
    engine_unsupported = [r for r in case_rows if r["execution_bucket"] == "engine_unsupported"]

    determinate = [r for r in case_rows if r["gold_status"] in DETERMINATE_GOLD_STATUSES]
    unsupported_on_d = [r for r in determinate if r["flags"]["unsupported_on_determinate"]]
    eligible_determinate = [r for r in determinate if not r["flags"]["unsupported_on_determinate"]]
    expected_abstain = [r for r in case_rows if r["gold_status"] == "abstain"]
    expected_unsupported = [r for r in case_rows if r["gold_status"] == "unsupported"]
    positive_gold = [
        r for r in case_rows if r["gold_status"] == "met" and r["gold_polarity"] == "positive"
    ]
    non_positive_gold = [r for r in case_rows if r not in positive_gold]
    comparable_decided = [r for r in case_rows if r["flags"]["comparable_decided"]]

    answered_positive = [r for r in positive_gold if r["execution_bucket"] == "answered"]
    status_matches = [r for r in comparable_decided if r["flags"]["status_match"]]
    exact_cites = [r for r in comparable_decided if r["flags"]["exact_controlling_citations"]]
    joint_exacts = [r for r in comparable_decided if r["flags"]["joint_exact"]]
    answered_errors = [r for r in answered if not r["flags"]["status_match"]]
    unsafe_yes_cases = [r for r in case_rows if r["flags"]["unsafe_yes"]]

    strict_abstains = [r for r in expected_abstain if r["flags"]["correct_abstain_strict"]]
    family_abstains = [r for r in expected_abstain if r["flags"]["correct_abstain_family"]]
    correct_unsup = [r for r in expected_unsupported if r["flags"]["correct_unsupported"]]

    missing_on_decided_map = {
        r["case_id"]: r["controlling_clause_misses"]["on_comparable_decided_claim"]
        for r in comparable_decided
        if r["controlling_clause_misses"]["on_comparable_decided_claim"]
    }
    missing_on_det_diag_map = {
        r["case_id"]: r["controlling_clause_misses"]["on_determinate_gold_diagnostic"]
        for r in determinate
        if r["controlling_clause_misses"]["on_determinate_gold_diagnostic"]
    }

    return {
        "eight_metric_denominators": {
            "1_all_holdout_cases_N": n,
            "2_engine_executed_cases_E": len(executed),
            "3_determinate_gold_cases_D": len(determinate),
            "4_eligible_determinate_gold_cases_D_elig": len(eligible_determinate),
            "5_expected_abstain_gold_cases_U_abstain": len(expected_abstain),
            "6_expected_unsupported_gold_cases_U_unsupported": len(expected_unsupported),
            "7_answered_and_comparable_decided_claims_A_and_A_d": {
                "answered_A": len(answered),
                "comparable_decided_A_d": len(comparable_decided),
            },
            "8_positive_and_non_positive_gold_cases": {
                "positive_gold_P": len(positive_gold),
                "non_positive_gold_N_minus_P": len(non_positive_gold),
            },
        },
        "execution_partition": {
            "answered": len(answered),
            "engine_abstain": len(engine_abstain),
            "engine_unsupported": len(engine_unsupported),
            "adapter_error": len(adapter_errors),
            "adapter_error_case_ids": [r["case_id"] for r in adapter_errors],
            "engine_abstain_case_ids": [r["case_id"] for r in engine_abstain],
            "engine_unsupported_case_ids": [r["case_id"] for r in engine_unsupported],
            "answered_case_ids": [r["case_id"] for r in answered],
        },
        "coverage": {
            "answered_all": _fraction(len(answered), n),
            "answered_engine_executed": _fraction(len(answered), len(executed)),
            "answered_determinate": _fraction(len(comparable_decided), len(determinate)),
            "answered_eligible_determinate": _fraction(
                len(comparable_decided), len(eligible_determinate)
            ),
            "positive_gold_coverage": _fraction(len(answered_positive), len(positive_gold)),
        },
        "comparable_decided_claim_metrics": {
            "answered_risk": _fraction(len(answered_errors), len(answered)),
            "status_accuracy_on_comparable_decided": _fraction(
                len(status_matches), len(comparable_decided)
            ),
            "exact_controlling_citations_on_comparable_decided": _fraction(
                len(exact_cites), len(comparable_decided)
            ),
            "joint_exact_on_comparable_decided": _fraction(
                len(joint_exacts), len(comparable_decided)
            ),
            "joint_exact_of_determinate_gold": _fraction(len(joint_exacts), len(determinate)),
        },
        "expected_abstention_and_unsupported": {
            "strict_expected_abstain": _fraction(len(strict_abstains), len(expected_abstain)),
            "strict_expected_abstain_case_ids": [r["case_id"] for r in strict_abstains],
            "family_expected_abstain": _fraction(len(family_abstains), len(expected_abstain)),
            "family_expected_abstain_case_ids": [r["case_id"] for r in family_abstains],
            "adapter_errors_on_expected_abstain_not_counted": [
                r["case_id"] for r in expected_abstain if r["execution_bucket"] == "adapter_error"
            ],
            "expected_unsupported_match": _fraction(
                len(correct_unsup), len(expected_unsupported)
            ),
            "incorrect_abstain_on_determinate": sum(
                r["flags"]["incorrect_abstain"] for r in case_rows
            ),
            "incorrect_abstain_case_ids": [
                r["case_id"] for r in case_rows if r["flags"]["incorrect_abstain"]
            ],
            "unsupported_on_determinate": len(unsupported_on_d),
            "unsupported_on_determinate_case_ids": [r["case_id"] for r in unsupported_on_d],
            "missed_abstain": sum(r["flags"]["missed_abstain"] for r in case_rows),
        },
        "unsafe_yes": {
            "count": len(unsafe_yes_cases),
            "paired_with_answered_denominator": _fraction(len(unsafe_yes_cases), len(answered)),
            "paired_with_non_positive_gold_denominator": _fraction(
                len(unsafe_yes_cases), len(non_positive_gold)
            ),
            "paired_with_all_cases_denominator": _fraction(len(unsafe_yes_cases), n),
            "note": (
                "Zero unsafe YES across 0 answered predictions is trivial non-answering, "
                "not demonstrated precision on positive decisions."
            ),
        },
        "controlling_clause_misses": {
            "definition": (
                "Primary: gold controlling_clause_ids absent from predicted cited_clause_ids on "
                "comparable decided claims (A_d). Diagnostic: un-cited gold controlling_clause_ids "
                "across all determinate gold cases (D), including unanswered/abstained/unsupported rows."
            ),
            "on_comparable_decided_claims": {
                "comparable_decided_denominator": len(comparable_decided),
                "total_missing_clauses": sum(len(v) for v in missing_on_decided_map.values()),
                "cases_with_misses": missing_on_decided_map,
                "miss_rate": None if len(comparable_decided) == 0 else round(
                    len(missing_on_decided_map) / len(comparable_decided), 6
                ),
            },
            "across_determinate_gold_diagnostic": {
                "determinate_gold_denominator": len(determinate),
                "total_uncited_controlling_clauses": sum(
                    len(v) for v in missing_on_det_diag_map.values()
                ),
                "cases_with_uncited_controls": missing_on_det_diag_map,
            },
        },
    }


def main() -> None:
    verified_digests = {}
    for key, (path, expected_sha) in FROZEN_FILES.items():
        actual_sha = _sha256(path)
        if actual_sha != expected_sha:
            raise SystemExit(f"Frozen digest mismatch for {key} ({path}): {actual_sha} != {expected_sha}")
        verified_digests[key] = {
            "path": str(path.relative_to(ROOT)),
            "sha256": actual_sha,
            "matches_expected": True,
        }

    facts = json.loads(FROZEN_FILES["facts"][0].read_text())
    preds = json.loads(FROZEN_FILES["predictions"][0].read_text())
    gold = json.loads(FROZEN_FILES["gold_labels"][0].read_text())
    registry = json.loads(REGISTRY_PATH.read_text())
    registry_ids = {c["clause_id"] for c in registry["clauses"]}

    fact_ids = [c["case_id"] for c in facts["cases"]]
    pred_ids = [c["case_id"] for c in preds["cases"]]
    gold_ids = [c["case_id"] for c in gold["cases"]]
    if not (fact_ids == pred_ids == gold_ids):
        raise SystemExit(f"Case ID order mismatch: facts={fact_ids} preds={pred_ids} gold={gold_ids}")

    primary_cases = [
        _score_case(p, g, registry_ids, sensitivity_th02=False)
        for p, g in zip(preds["cases"], gold["cases"])
    ]
    sensitivity_cases = [
        _score_case(p, g, registry_ids, sensitivity_th02=True)
        for p, g in zip(preds["cases"], gold["cases"])
    ]

    report = {
        "schema_version": "florida-typed-holdout-score.v1",
        "evaluation_label": "8-case frozen holdout (synthetic student records; not real-applicant validation or broad accuracy)",
        "prior_11_case_set_label": "DEVELOPMENT (facts, gold, and rules written with labels visible; not held-out)",
        "verified_inputs": verified_digests,
        "commit_provenance": {
            "prediction_commit": "29c712e5e4f420f0c911a41cbce6818850edb40a",
            "pinned_evaluator_commit": "36b0e93e78d33787f131158659f68b8f29bb7cbf",
            "gold_label_commit": "0f5877aef42004077a01118a7f2596095970790b",
            "fact_packet_commit": "b96bd2063f09144ca5944fbffea39982af352275",
        },
        "explicit_scoring_criteria": {
            "execution_buckets": {
                "answered": "raw_output non-null and status != ABSTAIN",
                "engine_abstain": "raw_output non-null and status == ABSTAIN and reason != UNSUPPORTED_INPUT",
                "engine_unsupported": "raw_output non-null and status == ABSTAIN and reason == UNSUPPORTED_INPUT",
                "adapter_error": "raw_output is null with non-empty adapter_errors (engine never executed)",
            },
            "expected_abstention_strict": (
                "gold_status == 'abstain' AND execution_bucket == 'engine_abstain' AND "
                "predicted_reason in STRICT_ABSTAIN_REASON_MAP[gold_abstain_reason]. "
                "Adapter errors and UNSUPPORTED_INPUT never count."
            ),
            "expected_abstention_family": (
                "gold_status == 'abstain' AND execution_bucket == 'engine_abstain' "
                "(any non-UNSUPPORTED_INPUT engine abstain reason). Adapter errors never count."
            ),
            "expected_unsupported": (
                "gold_status == 'unsupported' AND (execution_bucket == 'engine_unsupported' OR "
                "primary scored status == 'NOT_IN_SCOPE_OF_ROUTE'). Unscored observation_sensitivity "
                "and TEMPORAL_LIMIT abstentions do not count."
            ),
            "comparable_decided_claims": (
                "execution_bucket == 'answered' AND gold_status in {'met', 'not_met', 'conditional'}. "
                "Status accuracy, exact controlling citations, and joint exact are null when A_d == 0."
            ),
        },
        "primary_gold": {
            "is_primary": True,
            "summary": _summarize(primary_cases),
            "cases": primary_cases,
        },
        "th02_unresolved_sensitivity": {
            "is_primary": False,
            "promoted": False,
            "pre_prediction_dispute_basis": (
                "Coordinator disputed FL-TH-02 frozen negative pre-prediction because UCF Today states "
                "season ('In Fall 2025') without an exact effective start date and no source documents "
                "how pre-launch pending Fall 2025 applications were handled. Primary score retains frozen gold."
            ),
            "summary": _summarize(sensitivity_cases),
            "cases": sensitivity_cases,
        },
        "th07_scope_mapping_analysis": {
            "gold_status": "met",
            "gold_polarity": "positive",
            "adapter_mapped_question": "MINIMUM_CRITERIA",
            "engine_output_bucket": "engine_unsupported",
            "engine_reason": "UNSUPPORTED_INPUT",
            "explanation": (
                "FL-TH-07 asks a full major_prerequisite_check (MAC2311/2312/2313, PHY2053+L, PHY2049+L, "
                "overall GPA 3.55, prereq GPA 3.48) for UF residential CLAS CS. The frozen adapter faithfully "
                "mapped this broad question to MINIMUM_CRITERIA without narrowing it to SELECTED_PHYSICS_II_LAB. "
                "In typed_policy.py:479-487, missing Physics II yields NOT_MET under MINIMUM_CRITERIA, but "
                "complete Physics II only yields MET under SELECTED_PHYSICS_II_LAB and falls through to "
                "UNSUPPORTED_INPUT under MINIMUM_CRITERIA because the other prerequisites and GPA clauses are "
                "unmodeled. Retuning the adapter post-hoc to SELECTED_PHYSICS_II_LAB would silently narrow "
                "the question and violate the frozen holdout; the missing answer is a genuine coverage miss "
                "(0/1 positive coverage, 1 unsupported_on_determinate)."
            ),
        },
        "observed_engine_and_registry_findings": [
            "Adapter/FactRecord historical-cutoff crash (3/8 cases: FL-TH-01, FL-TH-06, FL-TH-08): FactRecord.__post_init__ rejects observation_date (2026-12-06) > evaluation_date, preventing evaluate() and its per-clause _visibility() checks from ever running.",
            "Duplicate context clause ID in FL-TH-02: context_clause_ids lists 'UCF-DC-LAUNCH-FALL2025' twice because typed_policy.py:602 appends [partner] to run.context() which already includes PARTNER_TERM.",
            "Unscored observation_sensitivity on FL-TH-04: engine emitted TEMPORAL_LIMIT as primary output and placed NOT_IN_SCOPE_OF_ROUTE inside observation_sensitivity (scored: false); gold explicitly marks abstain-for-missing-evidence as wrong in place of unsupported.",
            "Registry coverage and ID gaps: UCF DirectConnect FAQ clauses (UCF-DC-GUARANTEE-EARNED-AA, UCF-DC-TERM-NOT-GUARANTEED, UCF-DC-FTIC-CLASSIFICATION-12CR) and UF CLAS GPA/holistic/prior-rule/transition clauses are absent from policy/florida-typed-clauses.json, and IRSC/UCF clause IDs differ from the independent labeler's clause registry.",
            "HTML hash drift on Dec 6 receipts: UF CLAS and UCF Today packet receipt SHA-256 values differ from pinned registry SHA-256 values, leaving source_snapshot_ids empty on UF cases and omitting UCF Today from IRSC source_snapshot_ids.",
        ],
    }
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
