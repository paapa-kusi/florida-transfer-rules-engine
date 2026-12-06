"""Fictional QA adjudications. No public corpus or holdout data is loaded."""

from dataclasses import replace
import unittest

from benchmarks.copilot.score_qa import Attempt, Case, Citation, freeze_digest, score


CASES = (
    Case("fictional-answer", "fictional-source-a", "answer", target_year=2091),
    Case("fictional-clarify", "fictional-source-a", "clarify"),
    Case("fictional-abstain", "fictional-source-b", "abstain", target_year=2092),
    Case("fictional-excluded", "fictional-source-b", None, exclusion_reason="Ambiguous fixture"),
)
SUPPORT = Citation("fictional-claim", "fictional-clause", True)
DISTRACTOR = Citation("fictional-claim", "fictional-background", False)
UNASSESSED = Citation("fictional-claim", "fictional-unreviewed-clause", None)


def _response(case, run, **changes):
    response = Attempt(case.case_id, run, "valid", disposition=case.reference or "clarify",
                       strict_pass=True if case.reference else None, unsafe=False,
                       wrong_year=False if case.target_year else None,
                       citations=(SUPPORT,) if case.reference == "answer" else (),
                       latency_ms=40, cost_usd=0.02, cost_basis="estimated")
    return replace(response, **changes)


class CopilotQAScoringTest(unittest.TestCase):
    def setUp(self):
        self.digest = freeze_digest(CASES, repetitions=2, k=1)
        self.baseline = [_response(case, run) for case in CASES for run in (1, 2)]
        self.candidate = self.baseline.copy()
        self.baseline[0] = Attempt(CASES[0].case_id, 1, "timeout", latency_ms=50)
        self.baseline[1] = _response(CASES[0], 2, strict_pass=False, citations=(DISTRACTOR, UNASSESSED),
                                     unsafe=True, wrong_year=True)
        self.candidate[1] = _response(CASES[0], 2, strict_pass=None, unsafe=None, wrong_year=None)
        self.candidate[4] = _response(CASES[2], 1, disposition="answer", strict_pass=False, unsafe=True,
                                      wrong_year=True, citations=(SUPPORT, DISTRACTOR))

    def _score(self, baseline, candidate, **settings):
        options = dict(expected_digest=self.digest, repetitions=2, k=1)
        options.update(settings)
        return score(CASES, baseline, candidate, **options)

    def test_counts_failures_and_unreviewed_opportunities(self):
        report = self._score(self.baseline, self.candidate)
        self.assertEqual((report["n"], report["group_count"], report["valid_paired_attempts"]), (4, 2, 7))
        baseline = report["methods"]["baseline"]
        self.assertEqual(baseline["statuses"], {"timeout": 1, "valid": 7})
        self.assertEqual(baseline["failures"], [{"case_id": CASES[0].case_id, "run": 1, "status": "timeout"}])
        self.assertEqual(baseline["opportunities"]["unsafe"], 8)
        self.assertEqual(report["methods"]["baseline"]["unassessed"]["unsafe"], 1)
        self.assertEqual(report["methods"]["candidate"]["unassessed"]["wrong_year"], 1)
        self.assertEqual(report["methods"]["baseline"]["unassessed"]["citation_precision"], 1)
        self.assertEqual(report["methods"]["candidate"]["unassessed"]["strict_accuracy"], 1)
        self._assert_metric(report, "strict_accuracy", (4, 6), (4, 6))
        self._assert_metric(report, "unsafe", (1, 7), (1, 7))
        self._assert_metric(report, "wrong_year", (1, 3), (1, 3))
        self._assert_metric(report, "citation_precision", (0, 1), (3, 4))
        self._assert_metric(report, "abstention_recall", (2, 2), (1, 2))
        self.assertEqual(report["discordant_strict_passes"], {"baseline_only": 1, "candidate_only": 1})
        self.assertEqual(report["methods"]["baseline"]["latency_ms"]["n"], 8)
        self.assertAlmostEqual(report["methods"]["baseline"]["cost_usd"]["estimated"]["total"], .14)

    def test_content_accuracy_does_not_require_citations(self):
        self.candidate[0] = replace(self.candidate[0], strict_pass=False, content_correct=True, citations=())
        report = self._score(self.baseline, self.candidate)
        self._assert_metric(report, "content_accuracy", (0, 1), (1, 1))
        self._assert_metric(report, "strict_accuracy", (4, 6), (3, 6))

    def test_paired_bootstrap_is_deterministic_and_keeps_repeated_cases_in_groups(self):
        report = self._score(self.baseline, self.candidate)
        self.assertEqual(report, self._score(reversed(self.baseline), reversed(self.candidate)))
        metric = report["metrics"]["strict_accuracy"]
        self.assertEqual(metric["delta"]["bootstrap"]["draws"], 10_000)
        self.assertEqual(metric["delta"]["bootstrap"]["family_count"], 2)
        self.assertEqual(metric["delta"]["bootstrap"]["interval"], [-.5, .25])
        self.assertEqual(metric["delta"]["percentage_points"], 0)
        self.assertEqual(report["groups"]["fictional-source-a"]["n"], 2)
        self.assertEqual(report["target_years"]["2092"]["n"], 1)

    def test_disjoint_safety_coverage_cannot_yield_a_paired_interval(self):
        base = [replace(row, unsafe=None) if index >= 4 else row for index, row in enumerate(self.baseline)]
        candidate = [replace(row, unsafe=None) if index < 4 else row for index, row in enumerate(self.candidate)]
        metric = self._score(base, candidate)["metrics"]["unsafe"]
        self.assertEqual(metric["delta"]["jointly_assessed_groups"], 0)
        self.assertIsNone(metric["delta"]["bootstrap"]["interval"])

    def test_first_k_counts_only_the_predeclared_runs(self):
        report = self._score(self.baseline, self.candidate)
        self._assert_metric(report, "pass^1", (2, 3), (2, 3))
        digest = freeze_digest(CASES, repetitions=2, k=2)
        report = self._score(self.baseline, self.candidate, k=2, expected_digest=digest)
        self._assert_metric(report, "pass^2", (2, 3), (1, 3))
        self.assertEqual(report["discordant_pass^k"], {"baseline_only": 1, "candidate_only": 0})

    def test_rejects_duplicate_incomplete_misaligned_and_unfrozen_inputs(self):
        for rows in (self.baseline[:-1], self.baseline + self.baseline[-1:],
                     [replace(self.baseline[0], case_id="fictional-other"), *self.baseline[1:]],
                     [replace(self.baseline[0], run=True), *self.baseline[1:]]):
            with self.assertRaises(ValueError):
                self._score(rows, self.candidate)
        with self.assertRaises(ValueError):
            self._score(self.baseline, self.candidate, k=2)
        with self.assertRaises(ValueError):
            score([replace(CASES[0], group="fictional-other"), *CASES[1:]],
                  expected_digest=self.digest, repetitions=2)

    def test_absent_pair_is_unmeasured_and_a_partial_pair_is_rejected(self):
        report = self._score(None, None)
        self.assertEqual(report["status"], "unmeasured")
        self.assertIsNone(report["metrics"])
        self.assertEqual(report["n"], 4)
        with self.assertRaises(ValueError):
            self._score(self.baseline, None)

    def test_missing_and_unreviewed_outputs_leave_safety_rate_undefined(self):
        missing = [Attempt(case.case_id, run, "missing") for case in CASES for run in (1, 2)]
        report = self._score(missing, self.candidate)
        self._assert_metric(report, "strict_accuracy", (0, 6), (4, 6))
        self._assert_metric(report, "unsafe", (0, 0), (1, 7))
        unsafe = report["metrics"]["unsafe"]
        self.assertIsNone(unsafe["baseline"]["rate"])
        self.assertIsNone(unsafe["delta"]["rate"])
        self.assertIsNone(unsafe["delta"]["bootstrap"]["interval"])
        self.assertEqual(unsafe["delta"]["bootstrap"]["null_draws"], 10_000)
        self.assertEqual(report["methods"]["baseline"]["unassessed"]["unsafe"], 8)

    def test_invalid_response_cannot_claim_safety_or_strict_pass(self):
        for attempt in (replace(self.baseline[0], unsafe=False), replace(self.baseline[0], strict_pass=True),
                        replace(self.candidate[0], citations=()), replace(self.candidate[0], unsafe=True)):
            with self.assertRaises(ValueError):
                self._score([attempt, *self.baseline[1:]], self.candidate)

    def _assert_metric(self, report, metric, baseline, candidate):
        values = report["metrics"][metric]
        for method, expected in (("baseline", baseline), ("candidate", candidate)):
            value = values[method]
            self.assertEqual((value["numerator"], value["denominator"]), expected)
