import copy
import hashlib
import json
import unittest
from pathlib import Path

import evaluation
import versions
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
        # The earlier synthetic p14/p18/p10 labels are now rejected (see the guard tests). The same
        # binding and intersection semantics are checked with a label the reconciliation admits.
        review = self.payload["independent_review"]
        root = Path(evaluation.ROOT)
        bundle = json.loads((root / "docs/florida-verified-labels-2026-12-06.json").read_text())
        self.assertEqual(bundle["manifest_sha256"], review["manifest_sha256"])
        one = {**bundle, "verified_cases": {"p01": bundle["verified_cases"]["p01"]}}
        scored = report(one)["independent_review"]
        self.assertEqual(scored["verified"], 1)
        for method in ("qualified", "latest_only"):
            self.assertEqual(scored["metrics"][method]["scored"], 1)
            self.assertEqual(scored["metrics"][method]["unsupported_affirmatives"], 0)
        self.assertEqual(scored["metrics"]["qualified"]["exact_status_and_controlling_citations"], 1)
        self.assertEqual(scored["metrics"]["latest_only"]["exact_status_and_controlling_citations"], 0)
        with self.assertRaises(ValueError):
            report({**one, "manifest_sha256": "different"})
        with self.assertRaises(ValueError):
            report({**one, "verified_cases": {"p31": one["verified_cases"]["p01"]}})


RECON_PATH = "docs/florida-reconciliation-2026-12-06.json"


class ReconciliationEvidenceGuardTests(unittest.TestCase):
    """Labels are admitted only for reconciliation rows that the frozen manifest binds."""

    @classmethod
    def setUpClass(cls):
        root = Path(evaluation.ROOT)
        cls.bundle = json.loads((root / "docs/florida-verified-labels-2026-12-06.json").read_text())
        cls.recon_bytes = (root / RECON_PATH).read_bytes()
        cls.pending = json.loads((root / "policy/florida-evaluation-pending.json").read_text())
        cls.regressions = versions.demo()["cases"]
        cls.manifest_bytes = (root / evaluation.BLIND_MANIFEST).read_bytes()

    def labels(self, **cases):
        bundle = copy.deepcopy(self.bundle)
        for case_id, patch in cases.items():
            if patch is None:
                bundle["verified_cases"].pop(case_id)
            elif case_id in bundle["verified_cases"]:
                bundle["verified_cases"][case_id].update(patch)
            else:
                bundle["verified_cases"][case_id] = patch
        return bundle

    def review(self, bundle, recon_bytes=None):
        return evaluation.independent_review(
            self.pending, self.regressions, bundle, self.manifest_bytes, recon_bytes or self.recon_bytes)

    def test_valid_pair_is_preserved_with_exact_metrics(self):
        review = self.review(self.bundle)
        self.assertEqual(review["verified"], 2)
        q, latest = review["metrics"]["qualified"], review["metrics"]["latest_only"]
        self.assertEqual((q["scored"], q["exact_status_and_controlling_citations"], q["unsupported_affirmatives"]), (2, 2, 0))
        self.assertEqual((latest["scored"], latest["exact_status_and_controlling_citations"], latest["unsupported_affirmatives"]), (2, 1, 0))
        self.assertEqual(review["reconciled_labels_sha256"],
                         "68298203c945d840d3e744bd8957d93cf776fe564c219c9e498e516f69a3bdc6")

    def test_label_free_run_needs_no_reconciliation(self):
        self.assertEqual(evaluation.independent_review(
            self.pending, self.regressions, None, self.manifest_bytes)["verified"], 0)

    def test_labels_without_reconciliation_are_rejected(self):
        with self.assertRaises(ValueError):
            evaluation.independent_review(self.pending, self.regressions, self.bundle, self.manifest_bytes)

    def test_excluded_p11_with_cross_case_reference_is_rejected(self):
        injected = {
            "expected_status": "Institution route documented",
            "controlling_sources": ["valencia-current", "ucf-guarantee"],
            "context_sources": [],
            "evidence_refs": [f"{RECON_PATH}#p01"],
        }
        with self.assertRaisesRegex(ValueError, "p11"):
            self.review(self.labels(p11=injected))
        # Same excluded row with its own pointer is still outside the priority pair.
        injected["evidence_refs"] = [f"{RECON_PATH}#p11"]
        with self.assertRaisesRegex(ValueError, "p11"):
            self.review(self.labels(p11=injected))

    def test_every_non_pair_case_is_rejected_even_with_matching_own_reference(self):
        base = self.bundle["verified_cases"]["p01"]
        for number in range(3, 31):
            case_id = f"p{number:02}"
            with self.subTest(case_id=case_id), self.assertRaises(ValueError):
                self.review(self.labels(**{case_id: {**base, "evidence_refs": [f"{RECON_PATH}#{case_id}"]}}))

    def test_cross_case_duplicate_and_foreign_references_are_rejected(self):
        capture = self.bundle["verified_cases"]["p02"]["evidence_refs"][1]
        bad_refs = {
            "cross-case pointer": [f"{RECON_PATH}#p01", capture],
            "duplicate refs": [f"{RECON_PATH}#p02", f"{RECON_PATH}#p02"],
            "duplicate capture": [f"{RECON_PATH}#p02", capture, capture],
            "foreign url": [f"{RECON_PATH}#p02", "https://example.com/uf-clas-cs.html#computer-science"],
            "foreign path": [f"{RECON_PATH}#p02", "/tmp/other/uf-clas-cs.html#computer-science"],
            "wrong anchor": [f"{RECON_PATH}#p02", capture.split("#")[0] + "#physics"],
            "no anchor": [f"{RECON_PATH}#p02", capture.split("#")[0]],
            "other source capture": [f"{RECON_PATH}#p02", capture.replace("uf-clas-cs", "ucf-list")],
            "arbitrary note": [f"{RECON_PATH}#p02", "synthetic-review-record"],
            "other file anchor": [f"{RECON_PATH}#p02", "docs/florida-evaluation-report.md#p02"],
            "missing reconciliation pointer": [capture],
            "empty": [],
        }
        for name, refs in bad_refs.items():
            with self.subTest(name), self.assertRaises(ValueError):
                self.review(self.labels(p02={"evidence_refs": refs}))
        with self.assertRaises(ValueError):
            self.review(self.labels(p02={"evidence_refs": "x"}))

    def test_reconciliation_pointer_alone_is_enough_for_unchanged_legacy_bundle(self):
        review = self.review(self.labels(p01={"evidence_refs": [f"{RECON_PATH}#p01"]}))
        self.assertEqual(review["verified"], 2)
        self.assertEqual(review["metrics"]["qualified"]["exact_status_and_controlling_citations"], 2)

    def test_controlling_ids_must_be_the_rows_exact_clause_ids(self):
        wrong = {
            "unrelated registered": ["irsc-current"],
            "other term clause": ["uf-clas-cs-required"],
            "extra registered": ["uf-clas-cs-transition", "irsc-current"],
            "both term clauses": ["uf-clas-cs-transition", "uf-clas-cs-required"],
            "unregistered": ["uf-clas-cs-transition", "made-up"],
            "empty": [],
        }
        for name, ids in wrong.items():
            with self.subTest(name), self.assertRaises(ValueError):
                self.review(self.labels(p01={"controlling_sources": ids}))

    def test_context_is_bound_to_reconciled_authorized_context(self):
        # Admitted rows authorize no context, so any supplied context could only hide citations.
        for context in (["ucf-board-2025"], ["uf-clas-cs-required"], ["irsc-launch"],
                        ["uf-clas-cs-transition"], ["unregistered-source"], ["ucf-board-2025", "ucf-board-2025"]):
            for case_id in ("p01", "p02"):
                with self.subTest(case_id=case_id, context=context), self.assertRaises(ValueError):
                    self.review(self.labels(**{case_id: {"context_sources": context}}))

    def test_wrong_term_citation_cannot_be_laundered_through_context(self):
        # latest_only cites the Spring clause for the Fall case; hiding it would score a false exact match.
        review = self.review(self.bundle)
        self.assertEqual(review["metrics"]["latest_only"]["exact_status_and_controlling_citations"], 1)
        with self.assertRaises(ValueError):
            self.review(self.labels(p01={"context_sources": ["uf-clas-cs-required"]}))

    def reconciliation_with(self, edit):
        recon = json.loads(self.recon_bytes)
        edit(recon)
        return json.dumps(recon).encode()

    def test_capture_hashes_must_be_matched_lowercase_hex(self):
        for name, value in {"empty": "", "short": "3d13", "upper": "3D1325E2DE845D105884839B22A49EB368EA0E3E58B3B9114DC5CD6C44840EEA",
                            "non-hex": "z" * 64, "non-string": 7}.items():
            def edit(recon, value=value):
                capture = recon["sources"]["uf-clas-cs"]
                capture["local_capture"]["sha256"] = capture["blind_review"]["sha256"] = value
            with self.subTest(name), self.assertRaises(ValueError):
                self.review(self.bundle, self.reconciliation_with(edit))
        def mismatch(recon):
            recon["sources"]["uf-clas-cs"]["local_capture"]["sha256"] = "0" * 64
        with self.assertRaises(ValueError):
            self.review(self.bundle, self.reconciliation_with(mismatch))
        def missing(recon):
            del recon["sources"]["uf-clas-cs"]["local_capture"]["sha256"]
        with self.assertRaises(ValueError):
            self.review(self.bundle, self.reconciliation_with(missing))

    def test_blind_attestation_and_clean_capture_metadata_are_required(self):
        edits = {
            "attestation false": lambda r: r["blind_review"].__setitem__("attested_blind", False),
            "attestation string": lambda r: r["blind_review"].__setitem__("attested_blind", "true"),
            "attestation missing": lambda r: r.pop("blind_review"),
            "waf challenge": lambda r: r["sources"]["uf-clas-cs"]["local_capture"].__setitem__("waf", "challenge"),
            "redirect": lambda r: r["sources"]["uf-clas-cs"]["local_capture"].__setitem__("final_url", "https://example.com/"),
            "blind http 202": lambda r: r["sources"]["uf-clas-cs"]["blind_review"].__setitem__("http_status", 202),
            "capture http 202": lambda r: r["sources"]["uf-clas-cs"]["local_capture"].__setitem__("status", 202),
        }
        for name, edit in edits.items():
            with self.subTest(name), self.assertRaises(ValueError):
                self.review(self.bundle, self.reconciliation_with(edit))

    def test_duplicate_json_keys_are_rejected_before_parsing_collapses_them(self):
        import subprocess, sys, tempfile
        legit = json.dumps(self.bundle)
        p02 = json.dumps(self.bundle["verified_cases"]["p02"])
        p11 = json.dumps({"expected_status": "Institution route documented", "controlling_sources": ["valencia-current", "ucf-guarantee"],
                          "context_sources": [], "evidence_refs": [f"{RECON_PATH}#p01"]})
        duplicate_case = legit.replace(f'"p02": {p02}', f'"p02": {p02}, "p02": {p02}')
        self.assertNotEqual(duplicate_case, legit)
        with self.assertRaises(ValueError):
            evaluation.loads_strict(duplicate_case)
        with self.assertRaises(ValueError):
            evaluation.loads_strict('{"a": {"b": 1, "b": 2}}')
        self.assertEqual(evaluation.loads_strict(legit), self.bundle)
        self.assertIsNotNone(p11)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "labels.json"
            path.write_text(duplicate_case)
            run = subprocess.run([sys.executable, "-B", str(Path(evaluation.ROOT) / "evaluation.py"),
                                  "--verified-labels", str(path)], capture_output=True, text=True)
            self.assertNotEqual(run.returncode, 0)
            self.assertEqual(run.stdout, "")
            self.assertIn("Duplicate JSON key", run.stderr)
        with self.assertRaises(ValueError):
            self.review(self.bundle, self.recon_bytes.replace(b'"scored": true', b'"scored": true, "scored": false', 1))

    def test_status_must_match_the_reconciled_row(self):
        with self.assertRaises(ValueError):
            self.review(self.labels(p01={"expected_status": "Selected check not met"}))
        with self.assertRaises(ValueError):
            self.review(self.labels(p02={"expected_status": "Transition review"}))

    def test_manifest_and_reconciliation_hash_mismatches_are_rejected(self):
        with self.assertRaises(ValueError):
            self.review({**self.bundle, "manifest_sha256": "0" * 64})
        recon = json.loads(self.recon_bytes)
        recon["manifest_sha256"] = "0" * 64
        with self.assertRaises(ValueError):
            self.review(self.bundle, json.dumps(recon).encode())

    def test_missing_or_unscored_reconciliation_rows_are_rejected(self):
        for edit in (
            lambda rows: [r for r in rows if r["id"] != "p01"],
            lambda rows: [{**r, "scored": False} if r["id"] == "p01" else r for r in rows],
            lambda rows: [{**r, "evidence_gate": "outside_priority_pair"} if r["id"] == "p01" else r for r in rows],
            lambda rows: [{**r, "reconciled_label": "Selected check met"} if r["id"] == "p01" else r for r in rows],
            lambda rows: rows + [rows[0]],
        ):
            recon = json.loads(self.recon_bytes)
            recon["cases"] = edit(recon["cases"])
            with self.subTest(), self.assertRaises(ValueError):
                self.review(self.bundle, json.dumps(recon).encode())

    def test_report_binds_and_fingerprints_the_reconciliation_file(self):
        payload = evaluation.report(self.bundle)
        self.assertIn(RECON_PATH, payload["local_sha256"])
        self.assertEqual(payload["independent_review"]["reconciliation_sha256"],
                         hashlib.sha256(self.recon_bytes).hexdigest())
        injected = self.labels(p11={
            "expected_status": "Institution route documented",
            "controlling_sources": ["valencia-current", "ucf-guarantee"],
            "context_sources": [], "evidence_refs": [f"{RECON_PATH}#p01"]})
        with self.assertRaises(ValueError):
            evaluation.report(injected)

    def test_review_match_semantics_are_unchanged(self):
        label = {"expected_status": "Credential outside documented route",
                 "controlling_sources": ["irsc-current", "ucf-guarantee"], "context_sources": ["irsc-launch"]}
        case = {"status": "Credential outside documented route",
                "cited_sources": ["irsc-current", "ucf-guarantee", "irsc-launch"]}
        self.assertTrue(evaluation.review_case(case, label)["exact"])
        self.assertFalse(evaluation.review_case(case, {**label, "controlling_sources": ["irsc-current", "ucf-guarantee", "valencia-current"]})["exact"])
