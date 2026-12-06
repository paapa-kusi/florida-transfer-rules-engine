"""Local fictional capture and fact fixtures for the pinned prediction bridge."""

from collections import Counter
import json
import unittest

import dev_adapter as adapter
import prediction_bridge as bridge
import score_typed
import test_dev_adapter as fixtures
from test_dev_adapter import BODY, CUTOFF, SOURCE, packet


def fictional_run(*, change_baseline=False, capture=BODY):
    evidence = fixtures.ExactClauseEvidenceTests()
    evidence.setUp()
    candidate_registry = json.loads(bridge.git_blob(bridge.CANDIDATE, bridge.REGISTRY))
    raw_clause = next(row for row in candidate_registry["clauses"]
                      if row["clause_id"] == evidence.clause.clause_id)
    raw_clause["source_sha256"] = adapter.digest(BODY)
    # Keep the actual registry shape and a known unreviewed role as a negative control.
    baseline_registry = json.loads(bridge.canonical(candidate_registry))
    if change_baseline:
        next(row for row in baseline_registry["clauses"]
             if row["clause_id"] == evidence.clause.clause_id)["summary"] = "Different fictional wording"
    document = json.loads(packet(sources=[evidence.source]))
    changes = {
        "credential": {},
        "unbound": {"source_tags": []},
        "later_term": {"question_as_of": "TARGET_TERM"},
        "route": {"question": "PARTNER_ROUTE", "target_term": "Spring 2025"},
    }
    for case_id, fields in changes.items():
        case = json.loads(packet(changes=fields))["cases"][0]
        case["case_id"] = case_id
        document["cases"].append(case)
    document["cases"].pop(0)
    document["case_count"] = len(changes)
    raw = bridge.canonical(document)
    return bridge._build(raw, adapter.digest(raw), {SOURCE: capture},
                         bridge.canonical(candidate_registry), bridge.canonical(baseline_registry),
                         bridge._load_baseline(bridge.git_blob(bridge.BASELINE, "typed_policy.py")),
                         {evidence.clause.clause_id: evidence.review})


def fictional_gold(receipt):
    clause_id, = receipt["scoring_authority"]["clause_bindings"]
    specs = {
        "credential": ("CREDENTIAL_OUTSIDE_ROUTE", "NEGATIVE", None, [clause_id]),
        "unbound": ("ABSTAIN", "ABSTAIN", "INSUFFICIENT_EVIDENCE", []),
        "later_term": ("ABSTAIN", "ABSTAIN", "TEMPORAL_LIMIT", []),
        "route": ("ABSTAIN", "ABSTAIN", "INSUFFICIENT_EVIDENCE", []),
    }
    rows = []
    for row in receipt["rows"]:
        case_id = row["case_id"]
        status, polarity, reason, citations = specs[case_id]
        rows.append(dict(case_id=case_id, input_sha256=row["input_sha256"],
                         family_id="credential" if case_id in ("credential", "later_term") else case_id,
                         source="synthetic", eligible=True, exclusion_reason=None, ambiguity_receipt=None,
                         status=status, polarity=polarity, abstain_reason=reason,
                         controlling_clause_ids=citations, allowed_version_ids=None))
    return dict(schema_version=1, fixture_sha256=receipt["fixture_sha256"],
                registry_sha256=receipt["registry_sha256"], registry_clause_ids=[clause_id], rows=rows)


class PredictionBridgeTests(unittest.TestCase):
    def test_facts_and_native_receipts_survive_paired_scoring(self):
        predictions, receipt = fictional_run()
        self.assertEqual((predictions, receipt), fictional_run())
        gold = fictional_gold(receipt)
        result = score_typed.score(gold, predictions["baseline"], predictions["candidate"])
        self.assertEqual(result["n"], 4)
        self.assertEqual(result["exclusions"], [])
        rows = {row["case_id"]: row for row in receipt["rows"]}
        self.assertEqual(rows["credential"]["baseline_input"]["evaluation_date"], CUTOFF)
        self.assertEqual(rows["credential"]["baseline_input"]["observation_date"], CUTOFF)
        self.assertEqual(rows["credential"]["baseline_input"]["source_snapshot_ids"], [SOURCE])
        self.assertEqual(rows["credential"]["baseline_output"]["status"], "CREDENTIAL_OUTSIDE_ROUTE")
        self.assertEqual(rows["credential"]["candidate"]["output"]["status"], "CREDENTIAL_OUTSIDE_ROUTE")
        self.assertEqual(rows["route"]["baseline_output"]["cited_clause_ids"], [])
        self.assertIsNone(rows["unbound"]["baseline_output"])
        self.assertIsNone(rows["unbound"]["candidate"]["output"])
        for prediction in predictions.values():
            outputs = [row["output"] for row in prediction["rows"]]
            self.assertEqual(Counter(out["outcome"] for out in outputs),
                             {"answered": 1, "unsupported": 2, "abstain_reasoned": 1})
            self.assertTrue(all(out["version_id"] is None for out in outputs))

    def test_changed_clause_fails_shared_identity_even_with_same_source_and_id(self):
        predictions, receipt = fictional_run(change_baseline=True)
        self.assertFalse(receipt["scoring_authority"]["clause_bindings"])
        self.assertTrue(receipt["rows"][0]["unshared_bound_clause_ids"])
        self.assertEqual(predictions["baseline"]["rows"][0]["output"]["reason"], "UNSHARED_CLAUSE_BINDING")
        self.assertEqual(predictions["candidate"]["rows"][0]["output"]["outcome"], "cast_error")
        self.assertEqual(receipt["rows"][0]["candidate"]["output"]["status"], "CREDENTIAL_OUTSIDE_ROUTE")

    def test_changed_capture_never_yields_a_binding(self):
        _, receipt = fictional_run(capture=BODY + b" ")
        self.assertFalse(receipt["admitted_clause_bindings"])
        self.assertTrue(all(row["baseline_output"] is None for row in receipt["rows"]))
        self.assertEqual(receipt["rows"][0]["candidate"]["source_issues"][SOURCE], "CAPTURE_BYTES_MISMATCH")


if __name__ == "__main__":
    unittest.main()
