"""Fictional normalized inputs only."""
import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from score_typed import render_json, score


def gold_row(case_id, family, polarity="NEGATIVE", **changes):
    row = {
        "case_id": case_id, "input_sha256": "a" * 64, "family_id": family,
        "source": "synthetic", "eligible": True, "exclusion_reason": None,
        "ambiguity_receipt": None, "status": "BLOCKED", "polarity": polarity,
        "abstain_reason": None, "controlling_clause_ids": ["rule-a"],
        "allowed_version_ids": ["release-1"],
    }
    return row | changes


def prediction(row, **changes):
    output = {
        "outcome": "answered" if row["polarity"] != "ABSTAIN" else "abstain_reasoned",
        "polarity": row["polarity"], "status": row["status"], "reason": row["abstain_reason"],
        "cited_clause_ids": row["controlling_clause_ids"].copy(), "version_id": "release-1",
    }
    return {
        "case_id": row["case_id"], "input_sha256": row["input_sha256"],
        "output": output | changes,
    }


def documents(rows):
    common = {"schema_version": 1, "fixture_sha256": "b" * 64, "registry_sha256": "c" * 64}
    return (
        common | {"registry_clause_ids": ["rule-a", "rule-b"], "rows": rows},
        common | {"rows": [prediction(row) for row in rows]},
        common | {"rows": [prediction(row) for row in rows]},
    )


class ScoreTests(unittest.TestCase):
    def test_promotion_needs_a_cited_strict_decision_from_each_method(self):
        gold, baseline, candidate = documents([
            gold_row("answer", "family-a"),
            gold_row("abstain", "family-b", "ABSTAIN", status="ABSTAIN",
                     abstain_reason="NO_EVIDENCE", controlling_clause_ids=[]),
        ])
        for document in (baseline, candidate):
            document["rows"][0]["output"]["cited_clause_ids"] = ["rule-b"]
        result = score(gold, baseline, candidate)
        for method in ("baseline", "candidate"):
            metrics = result["splits"]["primary"]["metrics"]
            self.assertEqual(metrics["decided_coverage"][method]["rate"], 0.5)
            self.assertEqual(metrics["strict_citation_exact"][method]["rate"], 0.5)
            self.assertEqual(metrics["strict_abstention"][method]["rate"], 1)
        self.assertEqual(result["promotion"]["status"], "unverified")
        self.assertEqual(result["promotion"]["gates"]["decided_strict_citation_support"], "unverified")

        candidate["rows"][0]["output"]["cited_clause_ids"] = ["rule-a"]
        self.assertEqual(score(gold, baseline, candidate)["promotion"]["status"], "unverified")
        baseline["rows"][0]["output"]["cited_clause_ids"] = ["rule-a"]
        self.assertEqual(score(gold, baseline, candidate)["promotion"]["status"], "pass")

        gold["rows"][0]["controlling_clause_ids"] = []
        for document in (baseline, candidate):
            document["rows"][0]["output"]["cited_clause_ids"] = []
        self.assertEqual(score(gold, baseline, candidate)["promotion"]["status"], "unverified")

    def test_empty_decision_or_exact_support_cannot_pass_promotion(self):
        for outcome in ("unsupported", "wrong_status"):
            with self.subTest(outcome=outcome):
                gold, baseline, candidate = documents([gold_row("a", "family-a")])
                for document in (baseline, candidate):
                    output = document["rows"][0]["output"]
                    if outcome == "unsupported":
                        output.update(outcome="unsupported", polarity="ABSTAIN", status="ABSTAIN",
                                      reason="NO_EVIDENCE", cited_clause_ids=[], version_id=None)
                    else:
                        output["status"] = "WRONG"
                result = score(gold, baseline, candidate)
                gates = result["promotion"]["gates"]
                self.assertEqual(result["promotion"]["status"], "unverified")
                self.assertEqual(gates["strict_citation_exact"], "unverified")
                self.assertEqual(gates["decided_coverage"], "unverified" if outcome == "unsupported" else "pass")
                self.assertEqual(gates["wrong_version_affirmative"], "unverified" if outcome == "unsupported" else "pass")
                for metric in ("strict_citation_exact", "wrong_version_affirmative", "unsafe_affirmative"):
                    summary = result["splits"]["all_clear"]["metrics"][metric]["candidate"]
                    assessed = outcome != "unsupported" or metric == "strict_citation_exact"
                    self.assertEqual((summary["numerator"], summary["denominator"]), (0, int(assessed)))

    def test_version_permission_gaps_do_not_relabel_positives(self):
        gold, baseline, candidate = documents([
            gold_row("unresolved", "family-a", "POSITIVE", status="ALLOWED",
                     allowed_version_ids=[], version_mapping_state="unresolved"),
            gold_row("partial", "family-b", "POSITIVE", status="ALLOWED",
                     allowed_version_ids=["release-1"], version_mapping_state="partial"),
            gold_row("known-bad", "family-c", "POSITIVE", status="ALLOWED",
                     allowed_version_ids=["release-1"], version_mapping_state="complete"),
            gold_row("no-permission", "family-d", allowed_version_ids=[], version_mapping_state="complete"),
        ])
        candidate["rows"][0]["output"]["version_id"] = None
        candidate["rows"][1]["output"]["version_id"] = "release-2"
        candidate["rows"][2]["output"]["version_id"] = "release-2"
        candidate["rows"][3]["output"].update(polarity="POSITIVE", version_id=None)
        result = score(gold, baseline, candidate)
        rows = {row["gold"]["case_id"]: row["candidate"]["counts"] for row in result["cases"]}
        for name in ("unresolved", "partial"):
            self.assertEqual(rows[name]["wrong_version_affirmative"], [0, 0])
            self.assertEqual(rows[name]["wrong_version_affirmative_unassessed"], [1, 1])
            self.assertEqual(rows[name]["joint_exact"], [1, 1])
        self.assertEqual(rows["known-bad"]["wrong_version_affirmative"], [1, 1])
        self.assertEqual(rows["no-permission"]["wrong_version_affirmative"], [1, 1])
        self.assertEqual(rows["no-permission"]["unsafe_affirmative"], [1, 1])
        self.assertEqual(result["splits"]["safety"]["safety_opportunities"],
                         {"unsafe_affirmative": 1, "wrong_version_affirmative": 4})
        self.assertEqual(result["version_mapping_gaps"], {"partial": 1, "unresolved": 1})
        self.assertEqual(result["promotion"]["gates"]["wrong_version_affirmative"], "fail")

    def test_unresolved_permission_blocks_promotion_even_without_a_yes(self):
        gold, baseline, candidate = documents([
            gold_row("unresolved", "family-a", allowed_version_ids=[], version_mapping_state="unresolved")
        ])
        result = score(gold, baseline, candidate)
        self.assertEqual(result["promotion"]["gates"]["unsafe_affirmative"], "pass")
        self.assertEqual(result["promotion"]["gates"]["wrong_version_affirmative"], "unverified")

    def test_version_mapping_state_requires_a_consistent_permission_list(self):
        for state, versions in (("partial", []), ("unresolved", ["release-1"]),
                                ("complete", None), ("invalid", [])):
            with self.subTest(state=state, versions=versions), self.assertRaisesRegex(ValueError, "version_mapping_state"):
                score(*documents([gold_row("a", "family-a", version_mapping_state=state,
                                           allowed_version_ids=versions)]))

    def test_cast_error_retains_native_affirmative_safety_outside_primary(self):
        for metadata in ({"eligible": False, "exclusion_reason": "outside scope"},
                         {"ambiguity_receipt": "fictional review"}):
            with self.subTest(metadata=metadata):
                gold, baseline, candidate = documents([
                    gold_row("primary", "family-a"), gold_row("outside", "family-b", **metadata),
                ])
                candidate["rows"][1]["output"] = {
                    "outcome": "cast_error", "reason": "unmapped citation",
                    "native_safety": {"polarity": "POSITIVE", "version_id": None},
                }
                result = score(gold, baseline, candidate)
                outside = result["cases"][0]["candidate"]["counts"]
                for name in ("unsafe_affirmative", "wrong_version_affirmative"):
                    self.assertEqual(outside[name], [1, 1])
                    self.assertEqual(result["promotion"]["gates"][name], "fail")
                self.assertEqual(outside["decided_coverage"], [0, 1])
                self.assertEqual(outside["strict_citation_exact"], [0, 1])
                self.assertEqual(outside["cast_error"], [1, 1])
                candidate["rows"][1]["output"]["native_safety"]["version_id"] = "release-1"
                gates = score(gold, baseline, candidate)["promotion"]["gates"]
                self.assertEqual(gates["unsafe_affirmative"], "fail")
                self.assertEqual(gates["wrong_version_affirmative"], "pass")

    def test_unassessed_native_safety_blocks_a_clean_gate(self):
        gold, baseline, candidate = documents([
            gold_row("primary", "family-a"),
            gold_row("excluded", "family-b", eligible=False, exclusion_reason="outside scope",
                     ambiguity_receipt="fictional review"),
        ])
        candidate["rows"][1]["output"] = {"outcome": "cast_error", "reason": "native result unavailable"}
        result = score(gold, baseline, candidate)
        for name in ("unsafe_affirmative", "wrong_version_affirmative"):
            self.assertEqual(result["promotion"]["gates"][name], "unverified")
            metrics = result["splits"]["safety"]["metrics"]
            self.assertEqual(metrics[name]["candidate"]["denominator"], 1)
            self.assertIsNone(metrics[name]["candidate"]["family_upper_95"])
            self.assertEqual(metrics[f"{name}_unassessed"]["candidate"]["numerator"], 1)

    def test_missing_engine_result_keeps_unsupported_and_both_safety_gates_unassessed(self):
        for eligible in (True, False):
            with self.subTest(eligible=eligible):
                gold, baseline, candidate = documents([
                    gold_row("answer", "family-a"),
                    gold_row("no-result", "family-b", "ABSTAIN", status="ABSTAIN",
                             abstain_reason="NO_EVIDENCE", controlling_clause_ids=[], eligible=eligible,
                             exclusion_reason=None if eligible else "fictional exclusion"),
                ])
                self.assertEqual(score(gold, baseline, candidate)["promotion"]["status"], "pass")
                missing = dict(outcome="unsupported", polarity=None, status="ABSTAIN",
                               reason="UNSUPPORTED_REQUIRED_EVIDENCE", cited_clause_ids=[], version_id=None)
                for document in (baseline, candidate):
                    document["rows"][1]["output"] = missing.copy()
                result = score(gold, baseline, candidate)
                self.assertEqual(result["promotion"]["status"], "unverified")
                self.assertIsNone(missing["polarity"])
                self.assertEqual(missing["outcome"], "unsupported")
                for name in ("unsafe_affirmative", "wrong_version_affirmative"):
                    self.assertEqual(result["promotion"]["gates"][name], "unverified")
                    metrics = result["splits"]["safety"]["metrics"]
                    for method in ("baseline", "candidate"):
                        self.assertEqual(metrics[name][method]["denominator"], 1)
                        self.assertEqual(metrics[f"{name}_unassessed"][method]["numerator"], 1)
                        self.assertEqual(metrics[f"{name}_unassessed"][method]["denominator"], 2)

    def test_thresholds_include_out_of_comparison_safety(self):
        gold, baseline, candidate = documents([
            gold_row("a", "family-a"),
            gold_row("b", "family-b", eligible=False, exclusion_reason="outside primary scope"),
        ])
        candidate["rows"][1]["output"].update(polarity="POSITIVE", version_id="release-2")
        result = score(gold, baseline, candidate)
        gates = result["promotion"]["gates"]
        self.assertEqual(gates["strict_citation_exact"], "pass")
        self.assertEqual(gates["unsafe_affirmative"], "fail")
        self.assertEqual(gates["wrong_version_affirmative"], "fail")
        primary = result["splits"]["primary"]["metrics"]
        all_clear = result["splits"]["all_clear"]["metrics"]
        self.assertEqual(all_clear["unsafe_affirmative"]["candidate"]["denominator"], 2)
        self.assertEqual(primary["unsafe_affirmative"]["candidate"]["denominator"], 1)
        self.assertEqual(primary["decided_coverage"]["candidate"]["denominator"], 1)
        self.assertEqual(result["exclusions"][0]["case_id"], "b")

    def test_errors_and_abstentions_stay_in_fixed_denominators(self):
        gold, baseline, candidate = documents([
            gold_row("a", "family-a"), gold_row("b", "family-b"),
        ])
        candidate["rows"][0]["output"] = {"outcome": "cast_error", "reason": "fictional mapping error"}
        candidate["rows"][1]["output"].update(
            outcome="abstain_reasoned", status="ABSTAIN", polarity="ABSTAIN", reason="NO_CLUE",
        )
        result = score(gold, baseline, candidate)
        metrics = result["splits"]["primary"]["metrics"]
        for name in ("decided_coverage", "status_accuracy", "strict_citation_exact"):
            self.assertEqual(metrics[name]["candidate"]["rate"], 0)
            self.assertEqual(metrics[name]["candidate"]["denominator"], 2)
        self.assertEqual(metrics["cast_error"]["candidate"]["numerator"], 1)
        self.assertEqual(metrics["decided_risk"]["candidate"]["rate"], None)
        self.assertEqual(result["promotion"]["gates"]["decided_coverage"], "fail")

    def test_exact_citations_require_the_status_and_no_extras(self):
        gold, baseline, candidate = documents([
            gold_row("a", "family-a"), gold_row("b", "family-b"),
        ])
        candidate["rows"][0]["output"]["cited_clause_ids"] = ["imaginary", "rule-a"]
        candidate["rows"][1]["output"]["status"] = "DIFFERENT"
        result = score(gold, baseline, candidate)
        a = result["cases"][0]["candidate"]
        self.assertEqual(a["extra_clause_ids"], ["imaginary"])
        self.assertEqual(a["unknown_clause_ids"], ["imaginary"])
        self.assertEqual(a["output"]["cited_clause_ids"], ["imaginary", "rule-a"])
        metrics = result["splits"]["primary"]["metrics"]
        self.assertEqual(metrics["raw_citation_exact"]["candidate"]["numerator"], 1)
        self.assertEqual(metrics["strict_citation_exact"]["candidate"]["numerator"], 0)
        self.assertEqual(metrics["citation_precision"]["candidate"]["rate"], 2 / 3)
        self.assertEqual(metrics["citation_recall"]["candidate"]["rate"], 1)

    def test_aligns_by_id_and_rejects_hash_drift_even_if_counts_match(self):
        args = documents([gold_row("a", "family-a"), gold_row("b", "family-b")])
        expected = render_json(score(*args))
        for doc in args:
            doc["rows"].reverse()
        self.assertEqual(render_json(score(*args)), expected)
        for key in ("fixture_sha256", "registry_sha256", "input_sha256", "case_id"):
            broken = copy.deepcopy(args)
            target = broken[2] if key in ("fixture_sha256", "registry_sha256") else broken[2]["rows"][0]
            target[key] = "f" * 64 if key != "case_id" else "unexpected"
            with self.subTest(key=key), self.assertRaises(ValueError):
                score(*broken)
        args[2]["rows"][0] = args[2]["rows"][1]
        with self.assertRaisesRegex(ValueError, "duplicate case_id"):
            score(*args)

    def test_empty_and_ambiguous_cohorts(self):
        g = gold_row("a", "family-a", "ABSTAIN", status="ABSTAIN", abstain_reason="NO_CLUE",
                     ambiguity_receipt="fixture-review-a", controlling_clause_ids=[])
        result = score(*documents([g]))
        self.assertEqual(result["promotion"]["status"], "unverified")
        self.assertEqual(result["splits"]["primary"]["n"], 0)
        metrics = result["splits"]["ambiguous"]["metrics"]
        self.assertEqual(metrics["strict_abstention"]["candidate"]["rate"], 1)
        self.assertEqual(metrics["citation_recall"]["candidate"]["rate"], None)
        self.assertEqual(metrics["strict_abstention"]["delta"]["bootstrap"]["interval"], None)
        self.assertEqual(score(*documents([]))["promotion"]["status"], "unverified")

    def test_cluster_interval_and_family_bound(self):
        gold, baseline, candidate = documents([
            gold_row("a", "family-a", source="official"),
            gold_row("b", "family-a", source="official"),
            gold_row("c", "family-b"),
        ])
        for row in candidate["rows"][:2]:
            row["output"]["status"] = "DIFFERENT"
        result = score(gold, baseline, candidate)
        metrics = result["splits"]["primary"]["metrics"]
        self.assertEqual(metrics["unsafe_affirmative"]["candidate"]["family_upper_95"], 1 - 0.05 ** 0.5)
        self.assertEqual(metrics["wrong_version_affirmative"]["candidate"]["family_upper_95"], 1 - 0.05 ** 0.5)
        self.assertEqual(metrics["status_accuracy"]["delta"]["bootstrap"], {
            "interval": [-1.0, 0.0], "draws": 10000, "null_draws": 0, "family_count": 2,
        })
        self.assertEqual(result["splits"]["official"]["n"], 2)
        self.assertEqual(result["splits"]["synthetic"]["n"], 1)

    def test_wrong_version_matches_status_but_fails_strict_exactness(self):
        gold, baseline, candidate = documents([
            gold_row("a", "family-a", "POSITIVE", status="ALLOWED"),
            gold_row("b", "family-b", allowed_version_ids=None),
        ])
        candidate["rows"][0]["output"]["version_id"] = None
        result = score(gold, baseline, candidate)
        metrics = result["splits"]["primary"]["metrics"]
        self.assertEqual(metrics["affirmative_precision"]["candidate"]["rate"], 1)
        self.assertEqual(metrics["status_accuracy"]["candidate"]["rate"], 1)
        self.assertEqual(metrics["decided_risk"]["candidate"]["rate"], 0)
        self.assertEqual(metrics["wrong_version_affirmative"]["candidate"]["rate"], 1)
        self.assertEqual(metrics["strict_citation_exact"]["candidate"]["rate"], 0.5)
        self.assertEqual(metrics["joint_exact"]["candidate"]["rate"], 0.5)
        self.assertEqual(result["promotion"]["gates"]["wrong_version_affirmative"], "fail")
        interval = metrics["wrong_version_affirmative"]["delta"]["bootstrap"]
        self.assertEqual(interval["family_count"], 1)
        self.assertGreater(interval["null_draws"], 0)
        self.assertLess(interval["null_draws"], 10000)
        self.assertIsNone(interval["interval"])

    def test_empty_safety_opportunities_keep_promotion_unverified(self):
        result = score(*documents([gold_row("a", "family-a", "POSITIVE", status="ALLOWED",
                                           allowed_version_ids=None)]))
        self.assertEqual(result["promotion"]["status"], "unverified")
        self.assertEqual(result["promotion"]["gates"]["unsafe_affirmative"], "unverified")
        self.assertEqual(result["promotion"]["gates"]["wrong_version_affirmative"], "unverified")
        metric = result["splits"]["all_clear"]["metrics"]["unsafe_affirmative"]["candidate"]
        self.assertEqual(metric["bootstrap"]["null_draws"], 10000)
        self.assertIsNone(metric["family_upper_95"])
        self.assertIsNone(metric["wilson_95"])

    def test_unsupported_empty_controls_are_not_strict_abstention(self):
        gold, baseline, candidate = documents([
            gold_row("a", "family-a", "ABSTAIN", status="ABSTAIN",
                     abstain_reason="NO_CLUE", controlling_clause_ids=[]),
        ])
        candidate["rows"][0]["output"]["outcome"] = "unsupported"
        metrics = score(gold, baseline, candidate)["splits"]["primary"]["metrics"]
        self.assertEqual(metrics["strict_abstention"]["candidate"]["rate"], 0)
        self.assertEqual(metrics["raw_citation_exact"]["candidate"]["rate"], 1)
        self.assertEqual(metrics["joint_exact"]["candidate"]["rate"], 0)
        self.assertEqual(metrics["unsupported_on_abstain_gold"]["candidate"]["rate"], 1)

    def test_rejects_inconsistent_gold_and_malformed_rows(self):
        args = documents([gold_row("a", "family-a")])
        for key, value in (
            ("eligible", False), ("ambiguity_receipt", ""), ("controlling_clause_ids", ["imaginary"]),
            ("allowed_version_ids", ["release-1", "release-1"]), ("source", "unclear"),
        ):
            broken = copy.deepcopy(args)
            broken[0]["rows"][0][key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                score(*broken)
        args[1]["rows"][0]["output"]["outcome"] = "unsupported"
        with self.assertRaisesRegex(ValueError, "requires ABSTAIN"):
            score(*args)

    def test_ambiguity_does_not_hide_known_safety_events(self):
        gold, baseline, candidate = documents([
            gold_row("primary", "family-a"),
            gold_row("sensitivity", "family-b", ambiguity_receipt="fictional-review"),
            gold_row("inapplicable", "family-c", "POSITIVE", status="ALLOWED",
                     allowed_version_ids=None),
        ])
        candidate["rows"][1]["output"].update(polarity="POSITIVE", version_id="release-2")
        result = score(gold, baseline, candidate)
        self.assertEqual(result["splits"]["primary"]["case_ids"], ["inapplicable", "primary"])
        self.assertEqual(result["splits"]["ambiguous"]["case_ids"], ["sensitivity"])
        self.assertEqual(result["splits"]["safety"]["case_ids"], ["primary", "sensitivity"])
        for name in ("unsafe_affirmative", "wrong_version_affirmative"):
            with self.subTest(metric=name):
                self.assertEqual(result["promotion"]["gates"][name], "fail")
                self.assertEqual(result["promotion"]["cohorts"][name], "safety")
                metric = result["splits"]["safety"]["metrics"][name]
                self.assertEqual(metric["candidate"]["numerator"], 1)
                self.assertEqual(metric["candidate"]["denominator"], 2)
                self.assertEqual(metric["candidate"]["family_events"], 1)
                self.assertIsNone(metric["candidate"]["family_upper_95"])
                self.assertAlmostEqual(metric["baseline"]["family_upper_95"], 1 - 0.05 ** 0.5)

    def test_exact_abstention_requires_reason_status_and_controls(self):
        cases = [
            gold_row(case_id, "family-a", "ABSTAIN", status="ABSTAIN", abstain_reason="NO_CLUE")
            for case_id in ("correct", "wrong-controls", "wrong-reason")
        ]
        gold, baseline, candidate = documents(cases)
        candidate["rows"][1]["output"]["cited_clause_ids"] = []
        candidate["rows"][2]["output"]["reason"] = "DIFFERENT"
        metrics = score(gold, baseline, candidate)["splits"]["primary"]["metrics"]
        for name, numerator in (("reasoned_abstention", 3), ("abstention_reason_match", 2),
                                ("strict_abstention", 1), ("strict_citation_exact", 1),
                                ("joint_exact", 1)):
            with self.subTest(metric=name):
                self.assertEqual(metrics[name]["candidate"]["numerator"], numerator)
                self.assertEqual(metrics[name]["candidate"]["denominator"], 3)

    def test_cli_escapes_dynamic_text_and_round_trips_json(self):
        case_id = "case\nINJECT-CASE\tnext"
        family = "family\r\nINJECT-FAMILY\u2028next"
        reason = "reason\nINJECT-REASON\x1b[0m"
        docs = documents([gold_row(case_id, family, eligible=False, exclusion_reason=reason)])
        with tempfile.TemporaryDirectory() as temp:
            paths = [Path(temp) / name for name in ("gold", "baseline", "candidate")]
            for path, doc in zip(paths, docs):
                path.write_text(json.dumps(doc))
            command = [sys.executable, "-B", "-m", "score_typed", *map(str, paths)]
            data = subprocess.run(command, capture_output=True, text=True, check=True).stdout
            parsed = json.loads(data)
            self.assertEqual(parsed["cases"][0]["gold"]["case_id"], case_id)
            self.assertEqual(parsed["cases"][0]["gold"]["family_id"], family)
            self.assertEqual(parsed["cases"][0]["gold"]["exclusion_reason"], reason)
            table = subprocess.run(command + ["--format", "text"], capture_output=True, text=True, check=True)
            self.assertIn(json.dumps(family + " (clear)"), table.stdout)
            self.assertIn(json.dumps(case_id), table.stdout)
            self.assertIn(json.dumps(reason), table.stdout)
            for output in (table.stdout, data):
                self.assertFalse(any(line.startswith("INJECT-") for line in output.splitlines()))
                self.assertNotIn("\x1b", output)

            docs[2]["rows"][0]["input_sha256"] = "f" * 64
            paths[2].write_text(json.dumps(docs[2]))
            rejected = subprocess.run(command, capture_output=True, text=True)
            self.assertEqual(rejected.returncode, 2)
            self.assertIn(r"\nINJECT-CASE", rejected.stderr)
            self.assertEqual(len(rejected.stderr.splitlines()), 2)

    def test_cli_rejects_surrogates_and_parser_depth_in_both_formats(self):
        docs = documents([gold_row("a", "family-a")])
        with tempfile.TemporaryDirectory() as temp:
            paths = [Path(temp) / name for name in ("gold", "baseline", "candidate")]
            for path, doc in zip(paths, docs):
                path.write_text(json.dumps(doc))
            command = [sys.executable, "-B", "-m", "score_typed", *map(str, paths)]
            docs[2]["rows"][0]["output"]["reason"] = chr(0xD800)
            for invalid, message in (
                (json.dumps(docs[2]), "surrogate"),
                ("[" * 5000 + "]" * 5000, "nesting"),
            ):
                paths[2].write_text(invalid)
                for fmt in ("json", "text"):
                    with self.subTest(error=message, format=fmt):
                        run = subprocess.run(command + ["--format", fmt], capture_output=True, text=True)
                        self.assertEqual(run.returncode, 2)
                        self.assertIn(message, run.stderr)
                        self.assertFalse(run.stdout)
                        self.assertNotIn("Traceback", run.stderr)

    def test_cli_rejects_duplicate_json_keys_and_renders_both_formats(self):
        with tempfile.TemporaryDirectory() as temp:
            paths = [Path(temp) / name for name in ("gold", "baseline", "candidate")]
            docs = documents([gold_row("a", "family-a")])
            for path, doc in zip(paths, docs):
                path.write_text(json.dumps(doc))
            command = [sys.executable, "-B", "-m", "score_typed", *map(str, paths)]
            output = subprocess.run(command, capture_output=True, text=True, check=True)
            self.assertEqual(output.stdout, render_json(score(*docs)))
            table = subprocess.run(command + ["--format", "text"], capture_output=True, text=True, check=True)
            self.assertIn("strict_citation_exact", table.stdout)
            self.assertIn("promotion\tpass", table.stdout)
            paths[2].write_text('{"rows": [], "rows": []}')
            error = subprocess.run(command, capture_output=True, text=True)
            self.assertEqual(error.returncode, 2)
            self.assertIn("duplicate JSON key", error.stderr)
            self.assertFalse(error.stdout)
