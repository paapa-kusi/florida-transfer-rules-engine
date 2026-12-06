"""Score paired normalized predictions without importing policy code or loading fixtures.

Run python -m score_typed GOLD BASELINE CANDIDATE [--format json|text].
All three inputs have schema_version 1, fixture_sha256, registry_sha256 and rows.
The gold file supplies registry_clause_ids from the pinned registry. Each gold
row supplies case_id, input_sha256, family_id, source (official or synthetic),
eligible, exclusion_reason, ambiguity_receipt, status, polarity, abstain_reason,
controlling_clause_ids and allowed_version_ids. Null allowed_version_ids means
the temporal gate does not apply. Optional gold-row version_mapping_state
describes a temporal permission list: complete (including [] for known no
permission), partial (known permitted IDs plus unresolved permissions), or
unresolved ([] with no verified IDs). Rows without the field use the original
v1 rules, including rejection of an empty list for affirmative gold.
A listed ID in a partial mapping is assessable. An unmatched affirmative on
an incomplete mapping is unassessed. Any mapping gap blocks a clean temporal
gate, while known violations still fail it. Original opportunities and
mapping gaps are reported separately from assessed denominators.
An ambiguity receipt identifies the adjudication for a sensitivity
label, which is excluded from primary comparisons.

Each prediction row supplies the same case_id and input_sha256 and an output.
An output has outcome, polarity, status, reason, cited_clause_ids (in emitted
order) and version_id, or outcome=cast_error and reason on a mapping
failure. A cast error may carry native_safety with polarity and version_id
independently of the failed cast. Missing native_safety leaves applicable
safety opportunities unassessed. An affirmative without a proven version
counts as wrong-version on an applicable opportunity with complete permissions.
Status and reason tokens are normalized upstream. Schema v1 has no
expected-unsupported gold category, so an unsupported output earns no credit.
Its polarity may be null or a legacy ABSTAIN placeholder. Neither establishes
native safety.

The shared registry_sha256 binds the scoring authority and its clause namespace.
Each evaluator may use a distinct native registry digest. Integration must
verify the pinned fixture, scoring authority, case inputs, native registries
and the mappings from native evidence to shared clause and version IDs.
The scorer compares reported digests for alignment. Matching declarations
alone cannot authenticate the pinned bytes or establish mapping correctness.
This command reports diagnostic metric gates. Artifact custody is assessed
by the separate release command.

The primary split contains fixed eligible unambiguous cases. Promotion checks
status-and-citation exactness and decided coverage there. Its safety split
includes every row with the applicable opportunity, including ambiguous,
synthetic and primary-excluded rows. Source splits cover the unambiguous
rows of each source. The ambiguous split reports exactness sensitivity.
Status accuracy and decided risk measure status and polarity agreement
independently of temporal validity. Strict citation and joint exactness
also reject known wrong versions. Incomplete permissions stay visible in
the safety metrics and promotion gate. Citation precision and recall pool
clause counts rather than averaging cases.
Affirmative precision and recall measure polarity; status and version have
their own measures. An unsupported or failed cast never earns status credit.
"""

import argparse
from collections import Counter, defaultdict
import json
import math
from pathlib import Path
import platform
import random
import re
from typing import NamedTuple


DRAWS = 10_000
MAX_JSON_DEPTH = 6
SEED = 20261206
Z = 1.959963984540054
METHODS = ("baseline", "candidate")
OUTCOME_POLARITIES = {
    "answered": ("POSITIVE", "NEGATIVE"), "abstain_reasoned": ("ABSTAIN",), "unsupported": (None, "ABSTAIN"),
}
OUTCOMES = tuple(OUTCOME_POLARITIES)
OUTCOME_ERRORS = {
    "answered": "answered polarity must be POSITIVE or NEGATIVE",
    "abstain_reasoned": "requires ABSTAIN polarity and a reason for abstain_reasoned",
    "unsupported": "requires ABSTAIN or null polarity and a reason for unsupported",
}
BINDINGS = ("fixture_sha256", "registry_sha256")
IDENTITY = ("case_id", "input_sha256")
GOLD_KEYS = (*IDENTITY, "family_id", "source", "eligible", "exclusion_reason",
             "ambiguity_receipt", "status", "polarity", "abstain_reason",
             "controlling_clause_ids", "allowed_version_ids")
OUTPUT_KEYS = ("outcome", "polarity", "status", "reason", "cited_clause_ids", "version_id")
SAFETY_METRICS = ("unsafe_affirmative", "wrong_version_affirmative")
UNASSESSED_METRICS = tuple(f"{name}_unassessed" for name in SAFETY_METRICS)
MAPPING_GAPS = ("partial", "unresolved")
CLAUSE_METRICS = ("citation_precision", "citation_recall")
METRIC_NAMES = (
    "decided_coverage", "decided_risk", "status_accuracy", "raw_citation_exact",
    "strict_citation_exact", "joint_exact", *CLAUSE_METRICS,
    "affirmative_precision", "affirmative_recall", *SAFETY_METRICS, *UNASSESSED_METRICS,
    "reasoned_abstention", "abstention_reason_match", "strict_abstention",
    "incorrect_abstention", "unsupported",
    "unsupported_on_abstain_gold", "unsupported_on_decided_gold", "cast_error",
)


class CitationMatch(NamedTuple):
    cited: set
    controls: set

    missing: set
    extra: set
    shared: int
    exact: bool


def compare_citations(cited, controls, context=()):
    cited, controls = set(cited) - set(context), set(controls)
    return CitationMatch(cited, controls, controls - cited, cited - controls, len(cited & controls), cited == controls)


class DecisionMatch(NamedTuple):
    answered: bool
    abstained: bool
    unsupported: bool
    affirmative: bool
    negative: bool
    status: bool
    correct_abstain: bool
    reason: bool
    unsafe: bool


def compare_decision(output, expected_polarity, expected_reason, *, determinate, status_matches, status_on_abstain=False):
    outcome = output["outcome"]
    answered, abstained = outcome == "answered", outcome == "abstain_reasoned"
    affirmative = answered and output["polarity"] == "POSITIVE"
    negative = answered and output["polarity"] == "NEGATIVE"
    correct_abstain = abstained and not determinate
    status_eligible = (answered and determinate) or (status_on_abstain and correct_abstain)
    return DecisionMatch(answered, abstained, outcome == "unsupported", affirmative, negative,
                         status_eligible and status_matches, correct_abstain,
                         correct_abstain and output["reason"] == expected_reason,
                         affirmative and expected_polarity != "POSITIVE")


def fraction(numerator, denominator):
    return {"numerator": numerator, "denominator": denominator}


def _keys(value, expected, label):
    if not isinstance(value, dict) or value.keys() != set(expected):
        raise ValueError(f"{label} requires exactly {', '.join(expected)}")


def _string(value, label, nullable=False):
    if nullable and value is None:
        return
    if not isinstance(value, str) or not value.strip() or value != value.strip():
        raise ValueError(f"{label} must be a nonempty string without surrounding whitespace")
    try:
        value.encode("utf-8")
    except UnicodeEncodeError as error:
        raise ValueError(f"{label} contains a lone Unicode surrogate") from error


def _digest(value, label):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9a-f]{64}", value):
        raise ValueError(f"{label} must be a lowercase SHA-256 digest")


def _ids(value, label):
    if not isinstance(value, list):
        raise ValueError(f"{label} must be an array of IDs")
    for item in value:
        _string(item, label)
    if len(value) != len(set(value)):
        raise ValueError(f"{label} contains duplicate IDs")
    return set(value)


def _document(doc, label, gold=False):
    extra = ("registry_clause_ids",) if gold else ()
    _keys(doc, ("schema_version", *BINDINGS, "rows", *extra), label)
    if type(doc["schema_version"]) is not int or doc["schema_version"] != 1:
        raise ValueError(f"{label} requires schema_version 1")
    for key in BINDINGS:
        _digest(doc[key], f"{label}.{key}")
    if not isinstance(doc["rows"], list):
        raise ValueError(f"{label}.rows must be an array")
    return _index_rows(doc["rows"], label, gold)


def _index_rows(rows, label, gold):
    indexed = {}
    for row in rows:
        optional = ("version_mapping_state",) if gold and isinstance(row, dict) and "version_mapping_state" in row else ()
        _keys(row, (*GOLD_KEYS, *optional) if gold else (*IDENTITY, "output"), f"{label} row")
        case_id = row["case_id"]
        _string(case_id, f"{label}.case_id")
        _digest(row["input_sha256"], f"{label}[{case_id}].input_sha256")
        if case_id in indexed:
            raise ValueError(f"{label} has duplicate case_id {case_id!r}")
        indexed[case_id] = row
    return indexed


def _validate_gold(row, registry_ids):
    label = f"gold[{row['case_id']}]"
    for key in ("family_id", "status"):
        _string(row[key], f"{label}.{key}")
    for key in ("exclusion_reason", "ambiguity_receipt", "abstain_reason"):
        _string(row[key], f"{label}.{key}", nullable=True)
    if row["source"] not in ("official", "synthetic"):
        raise ValueError(f"{label}.source must be official or synthetic")
    eligible = row["eligible"]
    if type(eligible) is not bool or eligible == bool(row["exclusion_reason"]):
        raise ValueError(f"{label} requires explicit eligibility and a reason exactly when excluded")
    if row["polarity"] not in ("POSITIVE", "NEGATIVE", "ABSTAIN"):
        raise ValueError(f"{label} has invalid polarity")
    if (row["polarity"] == "ABSTAIN") != bool(row["abstain_reason"]):
        raise ValueError(f"{label} requires an abstain reason exactly for abstention gold")
    controls = _ids(row["controlling_clause_ids"], f"{label}.controlling_clause_ids")
    if controls - registry_ids:
        raise ValueError(f"{label} contains unregistered controlling IDs")
    _validate_permissions(row, label)


def _validate_permissions(row, label):
    versions, state = row["allowed_version_ids"], row.get("version_mapping_state")
    if "version_mapping_state" in row:
        _validate_mapping_state(versions, state, label)
    if versions is not None:
        _ids(versions, f"{label}.allowed_version_ids")
        if state is None and row["polarity"] == "POSITIVE" and not versions:
            raise ValueError(f"{label} has affirmative gold with no permitted version")


def _validate_mapping_state(versions, state, label):
    if (state not in ("complete", *MAPPING_GAPS) or not isinstance(versions, list)
            or (state == "unresolved" and versions) or (state == "partial" and not versions)):
        raise ValueError(f"{label}.version_mapping_state disagrees with the permission list")


def _validate_output(output, label):
    if isinstance(output, dict) and output.get("outcome") == "cast_error":
        return _validate_cast_error(output, label)
    _keys(output, OUTPUT_KEYS, label)
    _string(output["status"], f"{label}.status")
    for key in ("reason", "version_id"):
        _string(output[key], f"{label}.{key}", nullable=True)
    outcome, polarity = output["outcome"], output["polarity"]
    if outcome not in OUTCOMES:
        raise ValueError(f"{label} has an invalid outcome")
    if polarity not in OUTCOME_POLARITIES[outcome] or (outcome != "answered" and not output["reason"]):
        raise ValueError(f"{label} {OUTCOME_ERRORS[outcome]}")
    _ids(output["cited_clause_ids"], f"{label}.cited_clause_ids")


def _validate_cast_error(output, label):
    extra = ("native_safety",) if "native_safety" in output else ()
    _keys(output, ("outcome", "reason", *extra), label)
    _string(output["reason"], f"{label}.reason")
    if extra:
        safety = output["native_safety"]
        _keys(safety, ("polarity", "version_id"), f"{label}.native_safety")
        if safety["polarity"] not in ("POSITIVE", "NEGATIVE", "ABSTAIN"):
            raise ValueError(f"{label}.native_safety has invalid polarity")
        _string(safety["version_id"], f"{label}.native_safety.version_id", nullable=True)


def _version_violation(gold, safety):
    if safety is None:
        return None
    if safety["polarity"] != "POSITIVE" or safety["version_id"] in gold["allowed_version_ids"]:
        return False
    # A positive with no mapped version cannot be assessed against incomplete permissions.
    return None if gold.get("version_mapping_state") in MAPPING_GAPS else True


def _safety_opportunities(gold):
    return gold["polarity"] != "POSITIVE", gold["allowed_version_ids"] is not None


def _safety_counts(gold, safety):
    unsafe_opportunity, version_opportunity = _safety_opportunities(gold)
    unsafe = None if safety is None else safety["polarity"] == "POSITIVE"
    wrong_version = _version_violation(gold, safety) if version_opportunity else None
    return {
        "unsafe_affirmative": (unsafe_opportunity and unsafe is True, unsafe_opportunity and unsafe is not None),
        "wrong_version_affirmative": (wrong_version is True, version_opportunity and wrong_version is not None),
        "unsafe_affirmative_unassessed": (unsafe_opportunity and unsafe is None, unsafe_opportunity),
        "wrong_version_affirmative_unassessed": (version_opportunity and wrong_version is None, version_opportunity),
    }


def _project(gold, output, registry_ids):
    decision = compare_decision(
        output, gold["polarity"], gold["abstain_reason"], determinate=gold["polarity"] != "ABSTAIN",
        status_matches=(output.get("status"), output.get("polarity")) == (gold["status"], gold["polarity"]),
        status_on_abstain=True,
    )
    evaluable = decision.answered or decision.abstained
    safety = _safety_counts(gold, output if evaluable else output.get("native_safety"))
    citations = compare_citations(output.get("cited_clause_ids", ()), gold["controlling_clause_ids"])
    shared = citations.shared if evaluable else 0
    indicators = _verdict_counts(gold, output["outcome"], decision, citations.exact, safety)
    indicators.update({"citation_precision": (shared, len(citations.cited)),
                       "citation_recall": (shared, len(citations.controls)), **safety})
    return {
        "output": output,
        "missing_clause_ids": sorted(citations.missing),
        "extra_clause_ids": sorted(citations.extra),
        "unknown_clause_ids": sorted(citations.cited - registry_ids),
        "counts": {name: list(map(int, indicators[name])) for name in METRIC_NAMES},
    }


def _verdict_counts(gold, outcome, decision, citations_match, safety):
    gold_abstain = gold["polarity"] == "ABSTAIN"
    gold_affirmative = gold["polarity"] == "POSITIVE"
    true_affirmative = decision.affirmative and gold_affirmative
    cast_error = outcome == "cast_error"
    raw_exact = not cast_error and citations_match
    strict_exact = all((decision.status, raw_exact, not safety["wrong_version_affirmative"][0],
                        not gold_abstain or decision.reason))
    return {
        "decided_coverage": (decision.answered, True),
        "decided_risk": (decision.answered and not decision.status, decision.answered),
        "status_accuracy": (decision.status, True),
        "raw_citation_exact": (raw_exact, True),
        "strict_citation_exact": (strict_exact, True),
        "joint_exact": (strict_exact, True),
        "affirmative_precision": (true_affirmative, decision.affirmative),
        "affirmative_recall": (true_affirmative, gold_affirmative),
        "reasoned_abstention": (decision.correct_abstain, gold_abstain),
        "abstention_reason_match": (decision.reason, gold_abstain),
        "strict_abstention": (gold_abstain and strict_exact, gold_abstain),
        "incorrect_abstention": (decision.abstained and not gold_abstain, not gold_abstain),
        "unsupported": (decision.unsupported, True),
        "unsupported_on_abstain_gold": (decision.unsupported and gold_abstain, gold_abstain),
        "unsupported_on_decided_gold": (decision.unsupported and not gold_abstain, not gold_abstain),
        "cast_error": (cast_error, True),
    }


def _rate(num, den):
    return num / den if den else None


def _wilson(num, den):
    if not den:
        return None
    p = num / den
    scale = 1 + Z * Z / den
    center = (p + Z * Z / (2 * den)) / scale
    margin = Z * math.sqrt(p * (1 - p) / den + Z * Z / (4 * den * den)) / scale
    return [max(0.0, center - margin), min(1.0, center + margin)]


def _percentile(ordered, p):
    index = (len(ordered) - 1) * p
    lower = math.floor(index)
    upper = math.ceil(index)
    return ordered[lower] + (ordered[upper] - ordered[lower]) * (index - lower)


def _sample_weights(family_count):
    if family_count <= 1:
        return {(1,) * family_count: DRAWS}
    rng = random.Random(SEED)
    draws = Counter()
    for _ in range(DRAWS):
        weights = [0] * family_count
        for _ in range(family_count):
            weights[rng.randrange(family_count)] += 1
        draws[tuple(weights)] += 1
    return draws


def _interval(values, valid, families):
    interval = None
    if valid and families >= 2:
        values.sort()
        interval = [_percentile(values, p) for p in (0.025, 0.975)]
    return {"interval": interval, "draws": DRAWS, "null_draws": DRAWS - valid,
            "family_count": families}


def _draw_rates(weights, counts):
    bn = bd = cn = cd = 0
    for weight, (family_bn, family_bd, family_cn, family_cd) in zip(weights, counts):
        if weight:
            bn += weight * family_bn
            bd += weight * family_bd
            cn += weight * family_cn
            cd += weight * family_cd
    baseline, candidate = _rate(bn, bd), _rate(cn, cd)
    return baseline, candidate, _delta(baseline, candidate)


def _contributing_families(counts):
    return (
        sum(baseline_den > 0 for _, baseline_den, _, _ in counts),
        sum(candidate_den > 0 for _, _, _, candidate_den in counts),
        sum(bool(baseline_den or candidate_den) for _, baseline_den, _, candidate_den in counts),
    )


def _bootstrap(counts, draws):
    values, valid = [[], [], []], [0, 0, 0]
    contributing = _contributing_families(counts)
    if any(contributing):
        for weights, frequency in draws.items():
            for index, value in enumerate(_draw_rates(weights, counts)):
                if value is not None:
                    valid[index] += frequency
                    if contributing[index] >= 2:
                        values[index].extend([value] * frequency)
    return [_interval(entries, n, families) for entries, n, families in zip(values, valid, contributing)]


def _delta(baseline, candidate):
    return candidate - baseline if baseline is not None and candidate is not None else None


def _method_metric(name, counts, offset, interval):
    num = sum(row[offset] for row in counts)
    den = sum(row[offset + 1] for row in counts)
    metric = {**fraction(num, den), "rate": _rate(num, den), "bootstrap": interval,
              "wilson_95": None if name in CLAUSE_METRICS else _wilson(num, den)}
    if name in SAFETY_METRICS:
        families = interval["family_count"]
        metric.update(family_events=sum(row[offset] > 0 for row in counts),
                      family_upper_95=1 - 0.05 ** (1 / families) if families and not num else None)
    return metric


def _metric(name, counts, draws):
    intervals = _bootstrap(counts, draws)
    result = {method: _method_metric(name, counts, offset, interval)
              for method, offset, interval in zip(METHODS, (0, 2), intervals)}
    result["delta"] = {"rate": _delta(result["baseline"]["rate"], result["candidate"]["rate"]),
                       "bootstrap": intervals[2]}
    return result


def _summarize(cases, metric_names=METRIC_NAMES):
    by_family = defaultdict(list)
    for case in cases:
        by_family[case["gold"]["family_id"]].append(case)
    families = sorted(by_family)
    draws = _sample_weights(len(families))
    metrics = _summarize_metrics(by_family, families, draws, metric_names)
    _suppress_unassessed_bounds(metrics)
    eligible_ids = [case["gold"]["case_id"] for case in cases if case["gold"]["eligible"]]
    return {
        "n": len(cases), "eligible_n": len(eligible_ids), "family_count": len(families),
        "case_ids": [case["gold"]["case_id"] for case in cases], "eligible_case_ids": eligible_ids,
        "clause_disagreements": {
            method: {
                kind: sum(len(case[method][f"{kind}_clause_ids"]) for case in cases)
                for kind in ("missing", "extra", "unknown")
            }
            for method in METHODS
        },
        "metrics": metrics,
    }


def _summarize_metrics(by_family, families, draws, metric_names):
    return {name: _metric(name, [_family_counts(by_family[family], name) for family in families], draws)
            for name in metric_names}


def _family_counts(cases, name):
    pairs = [tuple(case[method]["counts"][name] for method in METHODS) for case in cases]
    return tuple(sum(column) for column in zip(*(first + second for first, second in pairs)))


def _suppress_unassessed_bounds(metrics):
    for name in set(SAFETY_METRICS) & metrics.keys():
        for method in METHODS:
            if metrics[f"{name}_unassessed"][method]["numerator"]:
                metrics[name][method]["family_upper_95"] = None


def _safety_gate(name, metrics, mapping_gaps):
    if metrics[name]["candidate"]["numerator"]:
        return "fail"
    if any(metrics[f"{name}_unassessed"][method]["numerator"] for method in METHODS):
        return "unverified"
    if name == "wrong_version_affirmative" and any(mapping_gaps.values()):
        return "unverified"
    return "pass" if _common_denominator(metrics[name]) else "unverified"


def _common_denominator(metric):
    candidate, baseline = (metric[method]["denominator"] for method in METHODS)
    return candidate and candidate == baseline


def _primary_gate(metric):
    if not _common_denominator(metric):
        return "unverified"
    candidate, baseline = (metric[method]["numerator"] for method in ("candidate", "baseline"))
    if candidate < baseline:
        return "fail"
    return "pass" if baseline else "unverified"


def _decided_citation_support(cases, method):
    return any(case[method]["output"]["outcome"] == "answered"
               and case[method]["counts"]["strict_citation_exact"][0]
               and case["gold"]["controlling_clause_ids"] for case in cases)


def _promotion(primary, safety, version_mapping_gaps, primary_cases):
    primary_names = ("strict_citation_exact", "decided_coverage")
    support_gate = "decided_strict_citation_support"
    cohorts = dict.fromkeys(SAFETY_METRICS, "safety") | dict.fromkeys((*primary_names, support_gate), "primary")
    gates = {name: _safety_gate(name, safety, version_mapping_gaps) for name in SAFETY_METRICS}
    gates.update({name: _primary_gate(primary[name]) for name in primary_names})
    gates[support_gate] = "pass" if all(_decided_citation_support(primary_cases, method) for method in METHODS) else "unverified"
    status = next(value for value in ("fail", "unverified", "pass") if value in gates.values())
    return {"status": status, "gates": gates, "cohorts": cohorts}


def _aligned_predictions(gold, gold_rows, predictions):
    for label, doc in zip(METHODS, predictions):
        rows = _document(doc, label)
        for key in BINDINGS:
            if doc[key] != gold[key]:
                raise ValueError(f"{label}.{key} does not match gold")
        if rows.keys() != gold_rows.keys():
            missing, extra = sorted(gold_rows.keys() - rows.keys()), sorted(rows.keys() - gold_rows.keys())
            raise ValueError(f"{label} case IDs do not match gold: missing={missing}, extra={extra}")
        yield label, rows


def _scored_cases(gold_rows, indexed, registry_ids):
    for case_id, gold_row in sorted(gold_rows.items()):
        _validate_gold(gold_row, registry_ids)
        case = {"gold": gold_row}
        for method, rows in indexed.items():
            row = rows[case_id]
            if row["input_sha256"] != gold_row["input_sha256"]:
                raise ValueError(f"{method}[{case_id}].input_sha256 does not match gold")
            _validate_output(row["output"], f"{method}[{case_id}].output")
            case[method] = _project(gold_row, row["output"], registry_ids)
        yield case


def _exclusions(cases):
    fields = {"eligibility": "exclusion_reason", "ambiguity_receipt": "ambiguity_receipt"}
    for case in cases:
        row = case["gold"]
        reasons = {name: row[key] for name, key in fields.items() if row[key]}
        if reasons:
            yield {"case_id": row["case_id"], "reasons": reasons}


def _splits(cases):
    ambiguity = {True: [], False: []}
    for case in cases:
        ambiguity[bool(case["gold"]["ambiguity_receipt"])].append(case)
    clear, ambiguous = ambiguity[False], ambiguity[True]
    primary = [case for case in clear if case["gold"]["eligible"]]
    safety = [case for case in cases if any(_safety_opportunities(case["gold"]))]
    splits = {
        "primary": _summarize(primary),
        "all_clear": _summarize(clear),
        "safety": _summarize(safety, (*SAFETY_METRICS, *UNASSESSED_METRICS)),
        "ambiguous": _summarize(ambiguous),
    }
    for source in ("official", "synthetic"):
        splits[source] = _summarize([case for case in clear if case["gold"]["source"] == source])
    splits["safety"]["safety_opportunities"] = {
        name: splits["safety"]["metrics"][f"{name}_unassessed"]["candidate"]["denominator"]
        for name in SAFETY_METRICS
    }
    return splits, primary


def score(gold, baseline, candidate):
    """Validate and score the three independent schema-v1 documents."""
    gold_rows = _document(gold, "gold", gold=True)
    registry_ids = _ids(gold["registry_clause_ids"], "gold.registry_clause_ids")
    indexed = dict(_aligned_predictions(gold, gold_rows, (baseline, candidate)))
    cases = list(_scored_cases(gold_rows, indexed, registry_ids))
    splits, primary = _splits(cases)
    states = Counter(row.get("version_mapping_state") for row in gold_rows.values())
    version_mapping_gaps = {state: states[state] for state in MAPPING_GAPS}
    by_family = defaultdict(lambda: defaultdict(list))
    for case in cases:
        scope = "ambiguous" if case["gold"]["ambiguity_receipt"] else "clear"
        by_family[case["gold"]["family_id"]][scope].append(case)
    return {
        "schema_version": 1, **{key: gold[key] for key in BINDINGS},
        "report_kind": "diagnostic_metrics",
        "procedure": {
            "python_version": platform.python_version(), "seed": SEED, "draws": DRAWS,
            "precision": "JSON uses Python float precision. Text uses six decimal places.",
            "uncertainty_note": (
                "Family clustering preserves within-family correlation. Family bounds assume independent "
                "families. Case-level Wilson intervals are descriptive. Intervals apply to these paired cohorts."
            ),
        },
        "n": len(cases), "exclusions": list(_exclusions(cases)), "cases": cases, "splits": splits,
        "version_mapping_gaps": version_mapping_gaps,
        "families": {
            family: {scope: _summarize(rows) for scope, rows in sorted(scopes.items())}
            for family, scopes in sorted(by_family.items())
        },
        "promotion": _promotion(splits["primary"]["metrics"], splits["safety"]["metrics"], version_mapping_gaps,
                                primary),
    }


def render_json(result):
    return json.dumps(result, sort_keys=True, indent=2, ensure_ascii=True, allow_nan=False) + "\n"


def _display(value):
    if value is None:
        return "unverified"
    if isinstance(value, list):
        return "[" + ", ".join(_display(item) for item in value) + "]"
    return f"{value:.6f}"


def _text_cell(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=True)


def render_text(result):
    procedure = result["procedure"]
    lines = [
        f"Paired score  n={result['n']}  Python {procedure['python_version']}  "
        f"draws={procedure['draws']}  seed={procedure['seed']}",
        procedure["uncertainty_note"],
        f"promotion\t{result['promotion']['status']}\tdiagnostic metrics only",
        f"version mapping gaps\t{_text_cell(result['version_mapping_gaps'])}",
        f"original safety opportunities\t{_text_cell(result['splits']['safety']['safety_opportunities'])}",
    ]
    for name, status in result["promotion"]["gates"].items():
        lines.append(f"{name}\t{status}\t{result['promotion']['cohorts'][name]}")
    family_groups = {
        f"{family} ({scope})": group
        for family, scopes in result["families"].items()
        for scope, group in scopes.items()
    }
    for title, groups in (("split", result["splits"]), ("family", family_groups)):
        for label, group in groups.items():
            lines.extend(_render_metric_group(title, label, group))
    lines.extend(["", "Case trace", "case\tfamily\tsource\tgold status\tcontrolling IDs\tbaseline\tcandidate"])
    lines.extend(_render_case(case) for case in result["cases"])
    if result["exclusions"]:
        lines.extend(["", "Primary exclusions", "case\treasons"])
        lines.extend(f"{_text_cell(row['case_id'])}\t{_text_cell(row['reasons'])}"
                     for row in result["exclusions"])
    return "\n".join(lines) + "\n"


def _render_metric_group(title, label, group):
    yield ""
    yield f"{title} {_text_cell(label)}  n={group['n']}  eligible={group['eligible_n']}  families={group['family_count']}"
    yield ("metric\tmethod\tn/d\trate\tcluster 95%\tnull draws\tfamilies\tWilson 95%\t"
           "family events\tzero-event family upper 95%")
    for name, metric in group["metrics"].items():
        for method, value in metric.items():
            bootstrap = value["bootstrap"]
            ratio = f"{value['numerator']}/{value['denominator']}" if method != "delta" else "-"
            yield "\t".join([
                name, method, ratio, _display(value["rate"]), _display(bootstrap["interval"]),
                str(bootstrap["null_draws"]), str(bootstrap["family_count"]),
                _display(value.get("wilson_95")), str(value.get("family_events", "-")),
                _display(value.get("family_upper_95")),
            ])


def _render_case(case):
    gold = case["gold"]
    cells = [gold["case_id"], gold["family_id"], gold["source"], gold["status"], gold["controlling_clause_ids"]]
    cells.extend({key: value for key, value in case[method].items() if key != "counts"} for method in METHODS)
    return "\t".join(_text_cell(cell) for cell in cells)


def _unique_json_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key {key!r}")
        result[key] = value
    return result


def loads_json(raw, *, max_depth=MAX_JSON_DEPTH):
    try:
        document = json.loads(raw, object_pairs_hook=_unique_json_object)
    except RecursionError as error:
        raise ValueError("JSON nesting exceeds the parser depth limit") from error
    # Python versions can accept different nesting depths in the decoder.
    pending = [(document, 1)]
    while pending:
        value, depth = pending.pop()
        if depth > max_depth:
            raise ValueError(f"JSON nesting exceeds the schema depth limit of {max_depth}")
        if isinstance(value, dict):
            pending.extend((item, depth + 1) for item in value.values())
        elif isinstance(value, list):
            pending.extend((item, depth + 1) for item in value)
        elif type(value) is float and not math.isfinite(value):
            raise ValueError("Non-finite JSON number")
    return document


def _read_json(path):
    return loads_json(path.read_text(encoding="utf-8"))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    for name in ("gold", *METHODS):
        parser.add_argument(name, type=Path)
    parser.add_argument("--format", choices=("json", "text"), default="json")
    args = parser.parse_args(argv)
    try:
        paths = (args.gold, args.baseline, args.candidate)
        result = score(*map(_read_json, paths))
    except (ValueError, OSError) as error:
        parser.error(_text_cell(str(error)))
    print((render_json if args.format == "json" else render_text)(result), end="")


if __name__ == "__main__":
    main()
