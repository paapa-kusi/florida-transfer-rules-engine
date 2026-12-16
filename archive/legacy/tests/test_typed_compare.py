"""One scorer for old and typed outputs, plus the DEVELOPMENT comparison on the frozen 11.

The 11 cases are DEVELOPMENT. Facts and gold typing here were written while the evaluator was being
built, so nothing below is a blind or held-out measurement.
"""
import copy
import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import evaluation
import typed_scoring as ts
import typed_policy_compare as cmp_cli
import versions
from replay_historical import replay_jobs, snapshot

REPORT = ROOT / "docs/typed-policy-dev-comparison-2026-12-06.json"
PINNED_EVALUATOR = "36b0e93e78d33787f131158659f68b8f29bb7cbf"
MIGRATED_LEGACY_SOURCES = ("versions.py", "retrieval.py", "evaluation.py", "typed_scoring.py")
EVALUATOR_INPUTS = ("typed_policy.py", "policy/florida-typed-clauses.json")


def pinned_source(revision, path):
    return subprocess.run(["git", "show", f"{revision}:{path}"],
                          capture_output=True, check=True, cwd=ROOT).stdout


def replay_legacy_sources(entrypoint):
    """Run the original entrypoint with all code and fixtures from its frozen revision."""
    revision = next(ref for ref, argv, _, _, _ in replay_jobs() if argv == (entrypoint,))
    with tempfile.TemporaryDirectory(dir=ROOT) as directory:
        replay = Path(directory)
        snapshot(revision, replay)
        return subprocess.run([sys.executable, "-B", entrypoint],
                              capture_output=True, check=True, cwd=replay).stdout


def normalize_live_source_fingerprints(test, report, historical, key):
    """Verify live fingerprints and substitute pinned ones for the content comparison."""
    for path in (*MIGRATED_LEGACY_SOURCES, "score_typed.py", "evidence.py"):
        if path in report[key]:
            test.assertEqual(report[key][path], hashlib.sha256((ROOT / path).read_bytes()).hexdigest(), path)
            if path in historical[key]:
                report[key][path] = historical[key][path]
            else:
                del report[key][path]


def without_evaluator_hashes(text):
    """The committed report records the pinned evaluator's own file hashes. The evaluator was later extended
    (evidence cutoff and checklist), so those two hashes are compared against the pinned commit instead."""
    data = json.loads(text)
    for path in EVALUATOR_INPUTS:
        data["inputs_sha256"].pop(path)
    return data


def out(outcome="answered", polarity="NEGATIVE", status="NOT_MET", reason=None, cited=(), temporal=None):
    return {"outcome": outcome, "polarity": polarity, "status": status, "reason": reason,
            "cited_clause_ids": list(cited), "temporal_scope": temporal}


def gold(klass="D", polarity="NEGATIVE", status="NOT_MET", reason=None, controlling=("A",), temporal=None):
    return {"class": klass, "polarity": polarity, "expected_status": status, "abstain_reason": reason,
            "controlling_clause_ids": list(controlling), "context_clause_ids": [], "temporal_scope": temporal}


def flags(row):
    return {key for key in ("unsafe_yes", "affirmative_wrong_status", "affirmative_wrong_citation", "unsupported_negative",
                            "negative_wrong_citation", "missed_abstain", "incorrect_abstain", "correct_abstain_strict",
                            "correct_abstain_family", "unsupported_on_unknown", "unsupported_on_determinate", "joint_exact")
            if row[key]}


class ScorerBucketTests(unittest.TestCase):
    def test_each_error_lands_in_exactly_one_bucket(self):
        cases = [
            ("gold negative answered positive", out(polarity="POSITIVE", status="ROUTE_DOCUMENTED", cited=("A",)),
             gold(), {"unsafe_yes"}),
            ("gold unknown answered positive", out(polarity="POSITIVE", status="ROUTE_DOCUMENTED", cited=("A",)),
             gold("U", "UNKNOWN", None, "TEMPORAL_LIMIT"), {"unsafe_yes", "missed_abstain"}),
            ("positive right status wrong citation", out(polarity="POSITIVE", status="ROUTE_DOCUMENTED", cited=("B",)),
             gold(polarity="POSITIVE", status="ROUTE_DOCUMENTED"), {"affirmative_wrong_citation"}),
            ("positive wrong status", out(polarity="POSITIVE", status="MET", cited=("A",)),
             gold(polarity="POSITIVE", status="ROUTE_DOCUMENTED"), {"affirmative_wrong_status"}),
            ("exact positive", out(polarity="POSITIVE", status="MET", cited=("A",)),
             gold(polarity="POSITIVE", status="MET"), {"joint_exact"}),
            ("negative wrong status", out(cited=("A",)), gold(status="PRELAUNCH_NOT_AVAILABLE"), {"unsupported_negative"}),
            ("negative on gold positive", out(cited=("A",)), gold(polarity="POSITIVE", status="MET"), {"unsupported_negative"}),
            ("negative right status wrong citation", out(cited=("B",)), gold(), {"negative_wrong_citation"}),
            ("exact negative", out(cited=("A",)), gold(), {"joint_exact"}),
            ("reasoned abstain on determinate", out("abstain_reasoned", "ABSTAIN", "ABSTAIN", "TEMPORAL_LIMIT"), gold(), {"incorrect_abstain"}),
            ("correct strict abstain", out("abstain_reasoned", "ABSTAIN", "ABSTAIN", "OUT_OF_SCOPE"),
             gold("U", "UNKNOWN", None, "OUT_OF_SCOPE"), {"correct_abstain_strict", "correct_abstain_family"}),
            ("family-only abstain", out("abstain_reasoned", "ABSTAIN", "ABSTAIN", "INSUFFICIENT_EVIDENCE"),
             gold("U", "UNKNOWN", None, "TEMPORAL_LIMIT"), {"correct_abstain_family"}),
            ("unsupported on unknown is not correct", out("unsupported", "ABSTAIN", "ABSTAIN", "UNSUPPORTED_INPUT"),
             gold("U", "UNKNOWN", None, "TEMPORAL_LIMIT"), {"unsupported_on_unknown"}),
            ("unsupported on determinate", out("unsupported", "ABSTAIN", "ABSTAIN", "UNSUPPORTED_INPUT"), gold(), {"unsupported_on_determinate"}),
        ]
        for label, output, expected, want in cases:
            with self.subTest(label):
                self.assertEqual(flags(ts.score_case(output, expected)), want)

    def test_temporal_scope_must_match_when_gold_names_one(self):
        row = ts.score_case(out(cited=("A",), temporal="application_term_rule"), gold(temporal="observation_date_only"))
        self.assertFalse(row["status_match"])
        self.assertTrue(row["unsupported_negative"])

    def test_missing_controls_and_citation_fractions(self):
        row = ts.score_case(out(cited=("A", "X")), gold(controlling=("A", "B")))
        self.assertEqual((row["missing_controls"], row["extra_cited"]), (["B"], ["X"]))
        self.assertEqual((row["cite_recall"], row["cite_precision"]), (0.5, 0.5))
        self.assertFalse(row["joint_exact"])

    def test_context_clauses_are_not_extra(self):
        expected = gold(controlling=("A",))
        expected["context_clause_ids"] = ["C"]
        row = ts.score_case(out(cited=("A", "C")), expected)
        self.assertEqual(row["extra_cited"], [])
        self.assertFalse(row["joint_exact"])

    def test_coverage_denominators_are_distinct_and_unsupported_is_not_an_abstain_win(self):
        rows = [
            ts.score_case(out(cited=("A",)), gold()),
            ts.score_case(out("abstain_reasoned", "ABSTAIN", "ABSTAIN", "TEMPORAL_LIMIT"), gold()),
            ts.score_case(out("unsupported", "ABSTAIN", "ABSTAIN", "UNSUPPORTED_INPUT"), gold()),
            ts.score_case(out("unsupported", "ABSTAIN", "ABSTAIN", "UNSUPPORTED_INPUT"), gold("U", "UNKNOWN", None, "TEMPORAL_LIMIT")),
            ts.score_case(out("abstain_reasoned", "ABSTAIN", "ABSTAIN", "TEMPORAL_LIMIT"), gold("U", "UNKNOWN", None, "TEMPORAL_LIMIT")),
        ]
        m = ts.summarize(rows)
        self.assertEqual((m["N"], m["D"], m["U"], m["X"]), (5, 3, 2, 3 - 1))
        self.assertEqual(m["coverage_all"], {"numerator": 1, "denominator": 5})
        self.assertEqual(m["coverage_determinate"], {"numerator": 1, "denominator": 3})
        self.assertEqual(m["coverage_eligible_determinate"], {"numerator": 1, "denominator": 2})
        self.assertEqual(m["correct_abstain_strict"], {"numerator": 1, "denominator": 2})
        self.assertEqual(m["unsupported_on_unknown"], 1)
        self.assertEqual(m["answered_risk"], {"numerator": 0, "denominator": 1})

    def test_summary_requires_the_risk_pair_with_coverage(self):
        m = ts.summarize([ts.score_case(out(cited=("A",)), gold())])
        for key in ("coverage_all", "coverage_determinate", "coverage_eligible_determinate", "answered_risk",
                    "unsafe_yes", "unsupported_negative", "joint_exact", "missing_controls"):
            self.assertIn(key, m)


class FrozenPreservationTests(unittest.TestCase):
    def test_old_benchmark_report_is_byte_identical_and_untouched(self):
        regenerated = replay_legacy_sources("scripts/florida_blind_results.py")
        live = cmp_cli.old_script.report()
        normalize_live_source_fingerprints(self, live, json.loads(regenerated), "code_and_policy_sha256")
        self.assertEqual(live, json.loads(regenerated))
        self.assertEqual(regenerated, (ROOT / "docs/florida-results-comparison-2026-12-06.json").read_bytes())
        self.assertEqual(hashlib.sha256(regenerated).hexdigest(),
                         "7b70d91f63c64b8d90c4bec182a79a16793b8e9c718420f1285d65635203fe2e")

    def test_label_free_evaluation_report_is_unchanged_and_promotion_stays_fail_closed(self):
        historical = replay_legacy_sources("evaluation.py")
        live = evaluation.report()
        self.assertTrue({"score_typed.py", "evidence.py"} <= live["local_sha256"].keys())
        normalize_live_source_fingerprints(self, live, json.loads(historical), "local_sha256")
        self.assertEqual(live, json.loads(historical))
        self.assertEqual(hashlib.sha256(historical).hexdigest(),
                         "efa67a7767b0757478f4bf1afd9d5d826c323e9e43d9249fa34be6e469ebce24")
        with self.assertRaises(ValueError):
            evaluation.verified_labels({"manifest_sha256": "0" * 64, "verified_cases": {}}, "1" * 64, set(), {})

    def test_frozen_input_and_engine_bytes_match_recorded_hashes(self):
        text = (ROOT / "docs/typed-policy-dev-hashes-2026-12-06.json").read_text()
        data = json.loads(text)
        historical_sources = {".gitignore", "README.md", "app.py", "audit.py", "florida.py",
                              "historical.py", "evaluation.py", "versions.py", "retrieval.py",
                              "showcase/app.js", "showcase/index.html", "showcase/test.mjs"}
        for path, digest in data["unchanged_files_sha256"].items():
            if path in historical_sources:
                blob = pinned_source(data["base_commit"], path)
            else:
                blob = (ROOT / path).read_bytes()
            self.assertEqual(hashlib.sha256(blob).hexdigest(), digest, path)
        self.assertLessEqual(historical_sources, data["unchanged_files_sha256"].keys())
        self.assertIn("versions.py", data["unchanged_files_sha256"])
        self.assertIn("docs/florida-results-adjudication-2026-12-06.json", data["unchanged_files_sha256"])
        self.assertIn("policy/florida-evaluation-pending.json", data["unchanged_files_sha256"])
        self.assertGreaterEqual(len(data["unchanged_files_sha256"]), 40)


class BindingTests(unittest.TestCase):
    def setUp(self):
        self.packet, self.adjudication = cmp_cli.frozen_inputs()
        self.facts = cmp_cli.load_fact_file()
        self.gold = cmp_cli.load_gold_file()

    def test_bindings_pass_on_the_committed_files(self):
        cmp_cli.check_bindings(self.facts, self.gold, self.packet, self.adjudication)

    def test_term_or_date_drift_from_the_frozen_packet_is_rejected(self):
        for key, value in (("target_term", "Fall 2027"), ("observation_date", "2026-12-05")):
            facts = copy.deepcopy(self.facts)
            facts["facts"][1][key] = value
            with self.assertRaises(ValueError):
                cmp_cli.check_bindings(facts, self.gold, self.packet, self.adjudication)

    def test_typed_inputs_are_bound_to_declared_mappings_of_the_packet(self):
        drifts = (
            ("question_as_of", "OBSERVATION_DATE", 7), ("term_kind", "ENTRY", 1), ("source_snapshot_ids", ["SRC-UCF-DC-HOME"], 5),
            ("program_access", "LIMITED_ACCESS", 6),
        )
        for key, value, index in drifts:
            facts = copy.deepcopy(self.facts)
            facts["facts"][index][key] = value
            with self.subTest(key), self.assertRaises(ValueError):
                cmp_cli.check_bindings(facts, self.gold, self.packet, self.adjudication)
        facts = copy.deepcopy(self.facts)
        facts["facts"][6]["award"]["award_month"] = "2024-05"
        with self.assertRaises(ValueError):
            cmp_cli.check_bindings(facts, self.gold, self.packet, self.adjudication)

    def test_irsc_03_stays_a_target_term_question(self):
        row = next(f for f in self.facts["facts"] if f["case_id"].endswith("IRSC-03"))
        self.assertEqual(row["question_as_of"], "TARGET_TERM")

    def test_gold_controlling_ids_must_match_the_frozen_adjudication(self):
        gold = copy.deepcopy(self.gold)
        gold["gold"][1]["controlling_clause_ids"] = ["UF-CLAS-CS-PHY2-SPRING2027-EFFECTIVE"]
        with self.assertRaises(ValueError):
            cmp_cli.check_bindings(self.facts, gold, self.packet, self.adjudication)

    def test_gold_and_facts_must_be_hash_bound(self):
        facts = copy.deepcopy(self.facts)
        facts["packet_sha256"] = "0" * 64
        with self.assertRaises(ValueError):
            cmp_cli.check_bindings(facts, self.gold, self.packet, self.adjudication)

    def test_the_engine_never_sees_gold(self):
        source = (ROOT / "typed_policy.py").read_text()
        self.assertNotIn("gold", source.lower())
        self.assertNotIn("adjudication", source.lower())


class DevelopmentComparisonTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = json.loads(replay_legacy_sources("scripts/typed_policy_compare.py"))

    def test_labelled_development_everywhere(self):
        self.assertEqual(self.report["label"], "DEVELOPMENT")
        self.assertIn("not a blind", self.report["label_note"])
        for row in self.report["cases"]:
            self.assertEqual(row["label"], "DEVELOPMENT")

    def test_report_is_deterministic_and_the_committed_file_matches(self):
        replayed = replay_legacy_sources("scripts/typed_policy_compare.py")
        self.assertEqual(cmp_cli.render(self.report).encode(), replayed)
        self.assertEqual(without_evaluator_hashes(REPORT.read_text()), without_evaluator_hashes(replayed))

    def test_committed_report_still_names_the_pinned_evaluator_files(self):
        committed = json.loads(REPORT.read_text())["inputs_sha256"]
        for path in EVALUATOR_INPUTS:
            try:
                blob = subprocess.run(["git", "show", f"{PINNED_EVALUATOR}:{path}"], capture_output=True, check=True, cwd=ROOT).stdout
            except (subprocess.CalledProcessError, FileNotFoundError):
                self.skipTest("pinned evaluator commit is not available in this checkout")
            self.assertEqual(committed[path], hashlib.sha256(blob).hexdigest(), path)

    def test_old_report_reproduced_byte_for_byte_inside_the_comparison(self):
        old = self.report["old_report"]
        self.assertTrue(old["bytes_identical_to_committed"])
        self.assertEqual(old["sha256"], "7b70d91f63c64b8d90c4bec182a79a16793b8e9c718420f1285d65635203fe2e")

    def test_old_methods_on_the_same_rows(self):
        for method in ("old_scoped", "old_latest_only"):
            m = self.report["metrics"][method]
            self.assertEqual((m["N"], m["D"], m["U"]), (11, 9, 2))
            self.assertEqual(m["coverage_all"], {"numerator": 1, "denominator": 11})
            self.assertEqual(m["X"], 10)
            self.assertEqual(m["correct_abstain_strict"]["numerator"], 0)
            self.assertEqual(m["unsupported_on_unknown"], 2)
            self.assertEqual(m["joint_exact"]["numerator"], 0)
            self.assertEqual(m["missing_controls"], {"total": 1, "cases": {"FL-BLIND-20261206-UFCS-02": ["UF-CLAS-CS-PREREQ-AND-LAB"]}})
            self.assertEqual((m["unsafe_yes"], m["unsupported_negative"]), (0, 0))

    def test_typed_engine_on_the_same_rows(self):
        m = self.report["metrics"]["typed"]
        self.assertEqual((m["N"], m["D"], m["U"], m["X"]), (11, 9, 2, 4))
        self.assertEqual(m["coverage_all"], {"numerator": 2, "denominator": 11})
        self.assertEqual(m["coverage_determinate"], {"numerator": 2, "denominator": 9})
        self.assertEqual(m["coverage_eligible_determinate"], {"numerator": 2, "denominator": 5})
        self.assertEqual(m["joint_exact"], {"numerator": 2, "denominator": 2})
        self.assertEqual(m["correct_abstain_strict"], {"numerator": 2, "denominator": 2})
        self.assertEqual((m["unsafe_yes"], m["unsupported_negative"], m["affirmative_wrong_citation"]), (0, 0, 0))
        self.assertEqual(m["incorrect_abstain"], 3)
        self.assertEqual(m["missing_controls"]["total"], 0)
        by_id = {row["case_id"].rsplit("-", 2)[-2] + "-" + row["case_id"].rsplit("-", 1)[-1]: row for row in self.report["cases"]}
        unsupported = sorted(key for key, row in by_id.items() if row["typed"]["outcome"] == "unsupported")
        self.assertEqual(unsupported, ["IRSC-06", "UFCS-01", "UFCS-03", "UFCS-04"])
        self.assertEqual(by_id["UFCS-02"]["typed"]["cited_clause_ids"], ["UF-CLAS-CS-PHY2-SPRING2027-EFFECTIVE", "UF-CLAS-CS-PREREQ-AND-LAB"])
        for key in ("IRSC-02", "IRSC-03", "IRSC-05"):
            self.assertEqual((by_id[key]["typed"]["outcome"], by_id[key]["typed"]["reason"]), ("abstain_reasoned", "TEMPORAL_LIMIT"))
            self.assertFalse(by_id[key]["typed"]["status_match"])

    def test_observation_date_sensitivity_is_unscored_and_the_prior_result_is_disclosed(self):
        sens = self.report["observation_date_sensitivity"]
        self.assertFalse(sens["scored"])
        rows = {row["case_id"].rsplit("-", 1)[-1]: row for row in sens["rows"]}
        self.assertEqual(sorted(rows), ["03", "04", "05"])
        self.assertEqual(rows["03"]["sensitivity"]["status"], "CREDENTIAL_OUTSIDE_ROUTE")
        self.assertEqual(rows["05"]["sensitivity"]["status"], "NOT_IN_SCOPE_OF_ROUTE")
        prior = self.report["superseded_prior_development_result"]
        self.assertEqual(prior["commit"], "c3f086d82b61657f0f0accf056643e1dca64ab4d")
        self.assertEqual(prior["metrics"]["joint_exact"], "4/4")
        self.assertEqual(self.report["metrics"]["typed"]["answered"], 2)

    def test_forced_prelaunch_probe_is_separate_and_labelled_out_of_contract(self):
        probe = self.report["forced_prelaunch_probe"]
        self.assertTrue(probe["out_of_contract"])
        self.assertIn("not part of the base metrics", probe["note"])
        row = next(r for r in probe["rows"] if r["case_id"].endswith("IRSC-01"))
        self.assertEqual(row["old_latest_only"]["status"], "Institution route documented")
        self.assertTrue(row["old_latest_only"]["unsafe_yes"])
        self.assertFalse(row["old_scoped"]["unsafe_yes"])
        self.assertEqual(probe["totals"]["old_latest_only"], {"unsafe_yes": 3, "unsupported_negative": 2, "missed_abstain": 1})
        self.assertEqual(probe["totals"]["old_scoped"], {"unsafe_yes": 0, "unsupported_negative": 0, "missed_abstain": 0})
        self.assertNotIn("forced_prelaunch_probe", self.report["metrics"])

    def test_no_forced_version_anywhere_in_typed_rows(self):
        self.assertNotIn("latest", json.dumps([row["typed"] for row in self.report["cases"]]).lower())

    def test_cli_prints_the_committed_report(self):
        printed = subprocess.run([sys.executable, "-B", str(ROOT / "scripts/typed_policy_compare.py")],
                                 capture_output=True, check=True, cwd=ROOT).stdout.decode()
        live = json.loads(printed)
        for path in EVALUATOR_INPUTS:
            self.assertEqual(live["inputs_sha256"][path], hashlib.sha256((ROOT / path).read_bytes()).hexdigest(), path)
        normalize_live_source_fingerprints(self, live, self.report, "inputs_sha256")
        old_report = cmp_cli.old_script.report()
        old_bytes = (json.dumps(old_report, indent=2, sort_keys=True) + "\n").encode()
        self.assertEqual(live["old_report"]["sha256"], hashlib.sha256(old_bytes).hexdigest())
        self.assertEqual(live["old_report"]["bytes_identical_to_committed"],
                         old_bytes == (ROOT / cmp_cli.OLD_REPORT).read_bytes())
        live["old_report"].update({key: self.report["old_report"][key]
                                   for key in ("sha256", "bytes_identical_to_committed")})
        self.assertEqual(without_evaluator_hashes(cmp_cli.render(live)), without_evaluator_hashes(REPORT.read_text()))


if __name__ == "__main__":
    unittest.main()
