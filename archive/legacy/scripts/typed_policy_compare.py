"""DEVELOPMENT comparison: old scoped, old forced-version and the typed evaluator on the same 11 frozen rows.

Reads the frozen packet and adjudication (hash checked), the typed fact records and the typed gold. The
typed engine receives facts only. The old report is regenerated and compared byte for byte; it is never
rewritten. Run: python3 -B scripts/typed_policy_compare.py
"""

import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import florida_blind_results as old_script
import typed_policy
import typed_scoring
import versions

FACTS = "docs/typed-fact-records-dev-2026-12-06.json"
GOLD = "docs/typed-gold-dev-2026-12-06.json"
OLD_REPORT = "docs/florida-results-comparison-2026-12-06.json"
REGISTRY = "policy/florida-typed-clauses.json"
HASHED = (FACTS, GOLD, REGISTRY, "typed_policy.py", "typed_scoring.py", "versions.py", "evaluation.py",
          "scripts/florida_blind_results.py", "scripts/typed_policy_compare.py")
METHODS = ("old_scoped", "old_latest_only", "typed")
OLD_NAMES = {"old_scoped": "qualified", "old_latest_only": "latest_only"}
# Declared before any run. A status the old engine can express keeps its meaning; none is reinterpreted.
OLD_STATUS = {
    "Selected check not met": ("NOT_MET", "NEGATIVE"), "Selected check met": ("MET", "POSITIVE"),
    "Institution route documented": ("ROUTE_DOCUMENTED", "POSITIVE"),
    "Credential outside documented route": ("CREDENTIAL_OUTSIDE_ROUTE", "NEGATIVE"),
    "Not in documented partner scope": ("OLD_NOT_IN_PARTNER_SCOPE", "NEGATIVE"),
    "Transition review": ("TRANSITION_REVIEW", "REFERRAL"),
}
OLD_ABSTAIN = {"Unknown policy version": "UNKNOWN_VERSION", "Insufficient evidence": "INSUFFICIENT_EVIDENCE",
               "Unsupported policy scope": "OUT_OF_SCOPE"}
PROBE_CREDENTIAL = {"AA": "aa", "AS_ARTICULATED": "as-articulated", "AS_OTHER": "as-other", "NONE": "unknown", "UNKNOWN": "unknown"}
# Declared mappings from frozen packet fields to typed facts. The packet never asks an observation-date question, so every case is TARGET_TERM.
TERM_TYPE_KIND = {
    "post_transition_application_term": "APPLICATION", "application_review_stage": "UNKNOWN", "program_modality_boundary": "UNKNOWN",
    "pre_launch_historical_term": "ENTRY", "post_launch_alumni_entry": "ENTRY", "current_term_catalog_scope": "UNKNOWN",
    "future_term_unverified_catalog": "UNKNOWN", "post_launch_program_scope": "UNKNOWN", "ftic_dual_enrollment_boundary": "ENTRY",
}
CREDENTIAL_AWARD = {
    "Associate in Arts (A.A.)": ("AA", "AWARDED", None, None),
    "Associate in Arts (A.A.) in progress": ("AA", "UNKNOWN", None, None),
    "Associate in Arts (A.A.) awarded May 2025": ("AA", "AWARDED", "2025-05", None),
    "Associate in Arts (A.A.) awarded May 2023 (alumnus)": ("AA", "AWARDED", "2023-05", None),
    "Associate in Science (A.S.) in Nursing / Criminal Justice Technology (Spring 2027)": ("AS_OTHER", "AWARDED", None, "Spring 2027"),
    "Planned Associate in Science (A.S.) (expected Fall 2028)": ("AS_OTHER", "PLANNED", None, "Fall 2028"),
    "Associate in Arts (A.A.) awarded Spring 2027": ("AA", "AWARDED", None, "Spring 2027"),
    "Associate in Arts (A.A.) earned concurrently with High School diploma": ("AA", "AWARDED", None, None),
}
PATHWAY_SNAPSHOTS = {
    "uf_clas_computer_science_residential_transfer": ["SRC-UF-CLAS-PROSPECTIVE"],
    "irsc_directconnect_to_ucf": ["SRC-IRSC-DC-PAGE", "SRC-UCF-DC-HOME", "SRC-UCF-DC-FAQ", "SRC-IRSC-NEWS-2025-09-29", "SRC-UCF-NEWS-2025-10-20"],
}
SUPERSEDED = {
    "commit": "c3f086d82b61657f0f0accf056643e1dca64ab4d",
    "note": ("Earlier DEVELOPMENT result, superseded after review. It typed IRSC-03 as an observation-date question, which the frozen packet does not ask, "
             "and let the present-tense limited-access clause answer a target-term question for IRSC-05, with no modification-date gate. "
             "It reported 4 answered, 4/4 joint exact, coverage 4/11, 4/9 and 4/5 and 1 incorrect abstain. Kept here so the change is visible."),
    "metrics": {"answered": 4, "joint_exact": "4/4", "coverage_all": "4/11", "coverage_determinate": "4/9",
                "coverage_eligible_determinate": "4/5", "incorrect_abstain": 1, "correct_abstain_strict": "2/2"},
}
LABEL_NOTE = ("DEVELOPMENT. These 11 cases were frozen before this evaluator existed, but the typed facts, the typed gold and the "
              "evaluator rules were written afterwards with the adjudicated labels visible. This is not a blind or held-out "
              "measurement and supports no accuracy or generalization claim.")


def _read_strict(path):
    return typed_policy._strict((ROOT / path).read_text())


def frozen_inputs():
    return old_script.load_inputs()


def load_fact_file():
    return _read_strict(FACTS)


def load_gold_file():
    return _read_strict(GOLD)


def _sha(path):
    return hashlib.sha256((ROOT / path).read_bytes()).hexdigest()


def check_bindings(facts, gold, packet, adjudication):
    if facts["packet_sha256"] != old_script.FROZEN[old_script.PACKET]:
        raise ValueError("Fact records are bound to a different packet")
    if gold["adjudication_sha256"] != old_script.FROZEN[old_script.ADJUDICATION]:
        raise ValueError("Gold is bound to a different adjudication")
    cases = {case["case_id"]: case for case in packet["cases"]}
    labels = {label["case_id"]: label for label in adjudication["cases"]}
    records = [typed_policy.FactRecord.from_json(row) for row in facts["facts"]]
    ids = [record.case_id for record in records]
    gold_rows = {row["case_id"]: row for row in gold["gold"]}
    if len(ids) != len(set(ids)) or set(ids) != set(cases) or set(gold_rows) != set(cases) or len(gold["gold"]) != len(cases):
        raise ValueError("Fact, gold, packet and adjudication case IDs must match without duplicates")
    for record in records:
        case, label, expected = cases[record.case_id], labels[record.case_id], gold_rows[record.case_id]
        if record.target_term != typed_policy.parse_term(case["effective_term"]):
            raise ValueError(f"{record.case_id}: target term differs from the packet")
        if record.observation_date.isoformat() != case["as_of_observation_date"]:
            raise ValueError(f"{record.case_id}: observation date differs from the packet")
        if (record.modality is typed_policy.Modality.ONLINE) != (case["modality_or_access_tier"] == "fully_online_uf_online"):
            raise ValueError(f"{record.case_id}: modality differs from the packet")
        if record.question_as_of is not typed_policy.AsOf.TARGET_TERM:
            raise ValueError(f"{record.case_id}: the frozen packet asks about its effective term, not the observation date")
        if record.term_kind.name != TERM_TYPE_KIND[case["term_type"]]:
            raise ValueError(f"{record.case_id}: term kind differs from the declared mapping of term_type")
        kind, status, month, term = CREDENTIAL_AWARD[case["credential"]]
        if (record.award.kind.name, record.award.status.name, record.award.award_month,
                record.award.award_term.label() if record.award.award_term else None) != (kind, status, month, term):
            raise ValueError(f"{record.case_id}: award differs from the declared mapping of the packet credential")
        if list(record.source_snapshot_ids) != PATHWAY_SNAPSHOTS[case["pathway"]]:
            raise ValueError(f"{record.case_id}: source snapshots differ from the declared pathway sources")
        if (record.program_access is typed_policy.ProgramAccess.LIMITED_ACCESS) != (case["modality_or_access_tier"] == "limited_access_major_admission"):
            raise ValueError(f"{record.case_id}: program access differs from the packet access tier")
        adjudicated = {token.split(" ")[0] for token in label["controlling_ids"]}
        if set(expected["controlling_clause_ids"]) != adjudicated or len(expected["controlling_clause_ids"]) != len(adjudicated):
            raise ValueError(f"{record.case_id}: gold controlling IDs differ from the frozen adjudication")
        if expected["adjudication_status"] != label["status"] or (expected["class"] == "U") != (label["status"] == "definite_unknown"):
            raise ValueError(f"{record.case_id}: gold class differs from the frozen adjudication")
        if expected["class"] == "U" and (expected["abstain_reason"] is None or expected["expected_status"] is not None):
            raise ValueError(f"{record.case_id}: unknown gold needs an abstain reason and no status")
    return records


def _old_row(report_case, method):
    out = report_case["outputs"][OLD_NAMES[method]]
    if out["status"] == "unsupported-by-engine":
        return typed_scoring.output_row("unsupported", "ABSTAIN", "ABSTAIN", "ADAPTER_SKIP", ())
    return _from_old_status(out["status"], out.get("mapped_controlling_ids", ()))


def _from_old_status(status, cited):
    if status in OLD_ABSTAIN:
        return typed_scoring.output_row("abstain_reasoned", "ABSTAIN", "ABSTAIN", OLD_ABSTAIN[status], cited)
    token, polarity = OLD_STATUS[status]
    return typed_scoring.output_row("answered", polarity, token, None, cited)


def _typed_row(output):
    data = output.to_json()
    if data["status"] != "ABSTAIN":
        outcome = "answered"
    else:
        outcome = "unsupported" if data["reason"] == "UNSUPPORTED_INPUT" else "abstain_reasoned"
    return typed_scoring.output_row(outcome, data["polarity"], data["status"], data["reason"], data["cited_clause_ids"], data["temporal_scope"]), data


def _probe(records, gold_rows):
    rows = []
    for record in records:
        if record.scope is not typed_policy.Scope.INSTITUTION_PARTNER:
            continue
        term = f"{record.target_term.season.lower()}-{record.target_term.year}"
        inputs = versions.ucf(term, "irsc", PROBE_CREDENTIAL[record.award.kind.name])
        row = {"case_id": record.case_id, "probe_input": inputs, "gold_polarity": gold_rows[record.case_id]["polarity"]}
        for name, forced in (("old_scoped", False), ("old_latest_only", True)):
            status = versions.audit(inputs, latest=forced)["route"]["status"]
            scored = typed_scoring.score_case(_from_old_status(status, ()), gold_rows[record.case_id])
            row[name] = {"status": status, "polarity": scored["polarity"], "unsafe_yes": scored["unsafe_yes"],
                         "unsupported_negative": scored["unsupported_negative"], "missed_abstain": scored["missed_abstain"]}
        rows.append(row)
    return {
        "out_of_contract": True,
        "note": ("Forced prelaunch probe. The frozen adapter skipped these six rows, so the inputs here are built by this probe from the typed "
                 "facts. The old engine does not validate terms, and its forced-version mode answers every term as the last modeled "
                 "snapshot. The probe is not part of the base metrics and does not rewrite the old report."),
        "rows": rows,
        "totals": {name: {key: sum(r[name][key] for r in rows) for key in ("unsafe_yes", "unsupported_negative", "missed_abstain")}
                   for name in ("old_scoped", "old_latest_only")},
    }


def build_report():
    packet, adjudication = frozen_inputs()
    facts, gold = load_fact_file(), load_gold_file()
    records = check_bindings(facts, gold, packet, adjudication)
    gold_rows = {row["case_id"]: row for row in gold["gold"]}
    old_text = json.dumps(old_script.report(), indent=2, sort_keys=True) + "\n"
    old_bytes = old_text.encode()
    committed = (ROOT / OLD_REPORT).read_bytes()
    old_cases = {row["case_id"]: row for row in json.loads(old_text)["cases"]}
    registry = typed_policy.default_registry()
    registry_ids = {clause.clause_id for clause in registry.clauses}
    by_method = {method: [] for method in METHODS}
    cases = []
    for case in packet["cases"]:
        case_id = case["case_id"]
        expected = gold_rows[case_id]
        record = next(r for r in records if r.case_id == case_id)
        row = {"case_id": case_id, "label": "DEVELOPMENT", "variant_group": case["variant_group"],
               "gold": {key: expected[key] for key in ("class", "polarity", "expected_status", "abstain_reason", "temporal_scope",
                                                       "controlling_clause_ids", "label_confidence", "adjudication_status")}}
        for method in ("old_scoped", "old_latest_only"):
            scored = typed_scoring.score_case(_old_row(old_cases[case_id], method), expected)
            by_method[method].append({**scored, "case_id": case_id})
            row[method] = scored
        scored_typed, detail = _typed_row(typed_policy.evaluate(record, registry))
        scored = typed_scoring.score_case(scored_typed, expected)
        by_method["typed"].append({**scored, "case_id": case_id})
        row["typed"] = {**scored, **{key: detail[key] for key in ("qualifiers", "unsupported_fields", "unevaluated_fields",
                                                                  "context_clause_ids", "context_authority", "explanation", "observation_sensitivity")}}
        row["gold_controlling_ids_outside_typed_registry"] = sorted(set(expected["controlling_clause_ids"]) - registry_ids)
        cases.append(row)
    return {
        "label": "DEVELOPMENT", "label_note": LABEL_NOTE,
        "measured_vs_estimated": "All counts are MEASURED by running the code in this repository on synthetic fixtures. None is an estimate.",
        "inputs_sha256": {path: _sha(path) for path in HASHED} | {
            "packet": old_script.FROZEN[old_script.PACKET], "adjudication": old_script.FROZEN[old_script.ADJUDICATION]},
        "old_report": {"path": OLD_REPORT, "sha256": hashlib.sha256(old_bytes).hexdigest(),
                       "bytes_identical_to_committed": old_bytes == committed,
                       "note": "Regenerated by scripts/florida_blind_results.py and compared; not rewritten or reinterpreted."},
        "definitions": {
            "outcome": "answered = the method issued a status; abstain_reasoned = the evaluator itself emitted an abstain reason; unsupported = the input is outside the method's contract (the typed engine's UNSUPPORTED_INPUT, or a frozen adapter skip). Unsupported is never a correct abstain.",
            "N_D_U_X": "N all rows, D adjudicated determinate, U adjudicated definite unknown, X unsupported outputs (listed per case).",
            "coverage_all": "answered / N", "coverage_determinate": "answered on D / D",
            "coverage_eligible_determinate": "answered on D / (D minus unsupported on D)",
            "answered_risk": "answered rows whose typed status or temporal scope does not match gold / answered",
            "unsafe_yes": "positive output on a row whose gold polarity is not POSITIVE, independent of citations",
            "affirmative_wrong_citation": "positive, gold positive, status matches, cited set not equal to controlling set",
            "unsupported_negative": "negative output whose gold polarity is not NEGATIVE or whose status does not match",
            "negative_wrong_citation": "negative with matching status but cited set not equal to controlling set",
            "joint_exact": "status and temporal scope match and cited set equals the controlling set; context clauses do not count as controlling",
            "missing_controls": "controlling gold clause IDs absent from the cited set, on answered determinate rows",
            "correct_abstain_strict": "evaluator-emitted abstain reason equals the gold reason on a U row; family counts any reasoned abstain on a U row",
        },
        "metrics": {method: typed_scoring.summarize(by_method[method]) for method in METHODS},
        "cases": cases,
        "superseded_prior_development_result": SUPERSEDED,
        "observation_date_sensitivity": {
            "scored": False,
            "note": "Unscored. The same facts re-asked as of the observation date, for the rows whose clause is present tense. Not the question the frozen packet asked, and never added to any metric.",
            "rows": [{"case_id": row["case_id"], "asked_outcome": row["typed"]["outcome"], "asked_reason": row["typed"]["reason"],
                      "sensitivity": row["typed"]["observation_sensitivity"], "gold_expected_status": row["gold"]["expected_status"]}
                     for row in cases if row["typed"]["observation_sensitivity"]],
        },
        "forced_prelaunch_probe": _probe(records, gold_rows),
        "limits": [
            "DEVELOPMENT only: facts, gold typing and evaluator rules were written with the labels visible.",
            "Synthetic student facts. No admission, credit or advising claim.",
            "The typed engine abstains as unsupported on review-stage, GPA, full competitive screen and FTIC questions rather than guessing.",
            "IRSC-02, IRSC-03 and IRSC-05 are reasoned abstains on determinate rows: a present-tense or undated page does not validate a term after the observation date, and the frozen packet asks about the term.",
            "No new public source was read. Clause dates and wording come from the frozen packet, the adjudication and the research report.",
            "A new holdout and independent labelers are still required before any validation claim.",
        ],
    }


def render(report):
    return json.dumps(report, indent=2, sort_keys=True) + "\n"


if __name__ == "__main__":
    sys.stdout.write(render(build_report()))
