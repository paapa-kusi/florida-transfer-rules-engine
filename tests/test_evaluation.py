import unittest

from evaluation import report


class EvaluationReportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.payload = report()

    def test_false_approvals_and_abstention_denominators(self):
        decisions = self.payload["decision_comparison"]
        qualified = decisions["qualified"]["metrics"]
        latest = decisions["latest_only"]["metrics"]
        self.assertEqual((qualified["exact"], qualified["total"]), (13, 13))
        self.assertEqual(qualified["dangerous_false_approvals"], 0)
        self.assertEqual((qualified["safe_abstentions"], qualified["required_abstentions"]), (4, 4))
        self.assertEqual(qualified["decided"], 9)
        self.assertEqual(latest["dangerous_false_approvals"], 3)
        self.assertEqual((latest["safe_abstentions"], latest["required_abstentions"]), (1, 4))
        self.assertEqual(latest["decided"], 12)
        unsafe = {row["id"] for row in decisions["latest_only"]["cases"] if row["dangerous_false_approval"]}
        self.assertEqual(unsafe, {"clas-term-unknown", "irsc-before", "irsc-rollout"})

    def test_same_question_wrong_version_retains_actual_citation(self):
        methods = self.payload["retrieval_comparison"]
        by_method = {method: {row["id"]: row for row in data["cases"]} for method, data in methods.items()}
        first = by_method["qualified"]["fall-complete"]
        latest = by_method["latest_only"]["fall-complete"]
        self.assertEqual(first["candidate_controlling_sources"], ["uf-clas-cs-transition"])
        self.assertEqual(latest["candidate_controlling_sources"], ["uf-clas-cs-required"])
        self.assertEqual(latest["status"], "Evidence found")
        self.assertFalse(latest["exact"])
        for rows in by_method.values():
            self.assertEqual(set(rows), set(by_method["qualified"]))
        self.assertEqual(methods["qualified"]["metrics"]["safe_abstentions"], 2)
        self.assertEqual(methods["keyword"]["metrics"]["failed_abstentions"], 2)
        for data in methods.values():
            self.assertIsNone(data["metrics"]["dangerous_false_approvals"])
            self.assertEqual(data["metrics"]["required_abstentions"], 2)

    def test_staged_cases_do_not_inflate_validation_or_source_claims(self):
        gate = self.payload["evidence_gate"]
        self.assertEqual(gate["status"], "blocked_external_evidence")
        self.assertEqual(gate["new_independently_labeled_cases"], 0)
        self.assertEqual(gate["staged_candidates"], 30)
        self.assertEqual(len(self.payload["decision_comparison"]["qualified"]["cases"]), 13)
        self.assertEqual(len(self.payload["retrieval_comparison"]["qualified"]["cases"]), 6)
        self.assertIn("not publisher artifacts", self.payload["definitions"]["provenance"])
        self.assertIn("not independently labeled controlling citations", self.payload["definitions"]["decision_citations"])
        self.assertEqual(report(), self.payload)

    def test_frozen_cases_are_separate_and_unverifiable_metrics_are_null(self):
        review = self.payload["independent_review"]
        self.assertEqual(review["proposed"], 30)
        self.assertEqual(review["verified"], 0)
        cases = {case["id"]: case for case in review["cases"]}
        self.assertEqual(list(cases), [f"p{i:02}" for i in range(1, 31)])
        self.assertEqual(cases["p07"]["curated_regression_id"], "irsc-before")
        self.assertIsNone(cases["p18"]["outputs"])
        self.assertIsNone(cases["p25"]["outputs"])
        self.assertIsNone(cases["p27"]["outputs"])
        for scores in review["metrics"].values():
            self.assertEqual(scores["evaluated"], 25)
            self.assertIsNone(scores["unsupported_affirmatives"])
            self.assertIsNone(scores["exact_status_and_controlling_citations"])
            self.assertEqual(scores["coverage"]["denominator"], 30)
            self.assertEqual(scores["coverage"]["numerator"] + scores["abstentions"], 25)
        for method, scores in review["metrics"].items():
            violations = {
                case["id"] for case in cases.values()
                if case["outputs"] and case["outputs"][method]["out_of_scope_affirmative"]
            }
            self.assertEqual(violations, {
                case_id for case_id in ("p29", "p30")
                if cases[case_id]["outputs"][method]["status"] == "Institution route documented"
            })
            self.assertEqual(scores["out_of_scope_affirmatives"], len(violations))

    def test_frozen_structural_metrics_without_labels(self):
        review = self.payload["independent_review"]
        for method, expected in (
            ("qualified", set()),
            ("latest_only", {"p06", "p07", "p08", "p14", "p17", "p24"}),
        ):
            flagged = {
                row["id"] for row in review["cases"]
                if row["outputs"] and row["outputs"][method]["wrong_version_affirmative"]
            }
            self.assertEqual(flagged, expected)
            metrics = review["metrics"][method]
            self.assertEqual(metrics["wrong_version_affirmatives"], len(expected))
            self.assertEqual(metrics["out_of_scope_affirmatives"], 0)
            self.assertEqual(metrics["scope_sensitive_evaluated"], 2)

    def test_reconciliation_uses_frozen_binding_and_verified_intersection(self):
        review = self.payload["independent_review"]
        label = {
            "expected_status": "Selected check met",
            "controlling_sources": ["uf-clas-cs-transition"],
            "context_sources": [],
            "evidence_refs": ["synthetic-review-record"],
        }
        labels = {"manifest_sha256": review["manifest_sha256"], "verified_cases": {"p14": label, "p18": label}}
        scored = report(labels)["independent_review"]
        self.assertEqual(scored["verified"], 2)
        qualified = scored["metrics"]["qualified"]
        latest = scored["metrics"]["latest_only"]
        self.assertEqual(qualified["scored"], 1)
        self.assertEqual(qualified["exact_status_and_controlling_citations"], 1)
        self.assertEqual(qualified["unsupported_affirmatives"], 0)
        self.assertEqual(latest["unsupported_affirmatives"], 1)
        with self.assertRaises(ValueError):
            report({**labels, "manifest_sha256": "different"})
        with self.assertRaises(ValueError):
            report({**labels, "verified_cases": {"p31": label}})

    def test_context_is_optional_and_missing_controlling_evidence_fails_exact(self):
        review = self.payload["independent_review"]
        label = {
            "expected_status": "Credential outside documented route",
            "controlling_sources": ["irsc-current", "ucf-guarantee"],
            "context_sources": ["irsc-launch"],
            "evidence_refs": ["synthetic-review-record"],
        }
        labels = {"manifest_sha256": review["manifest_sha256"], "verified_cases": {"p10": label}}
        scores = report(labels)["independent_review"]["metrics"]["qualified"]
        self.assertEqual(scores["exact_status_and_controlling_citations"], 1)
        label["controlling_sources"].append("valencia-current")
        scores = report(labels)["independent_review"]["metrics"]["qualified"]
        self.assertEqual(scores["exact_status_and_controlling_citations"], 0)
