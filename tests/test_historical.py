"""The official policy binds the rule; course and approval evidence are invented."""
import json
from pathlib import Path
import subprocess
import sys
import unittest

from historical import ACTIVE_CUTOFF, COURSE, HISTORICAL_POLICY, evaluate_course


class HistoricalCourseTest(unittest.TestCase):
    def test_matching_legacy_approval_does_not_require_active_listing(self):
        result = evaluate_course(COURSE, ("4",), "4", currently_active=False)
        self.assertEqual(result["status"], "Contributes")
        self.assertEqual(result["policy"]["id"], "icas-calgetc-v1.4-10.2.1")
        self.assertEqual(result["policy"]["url"], HISTORICAL_POLICY["url"])
        self.assertFalse(result["course"]["currently_active_in_assist"])
        self.assertEqual(result["course"]["provenance"], "synthetic")

    def test_unknown_and_mismatched_are_not_equivalent(self):
        unknown = evaluate_course(COURSE, None, "4", currently_active=False)
        mismatch = evaluate_course(COURSE, ("3",), "4", currently_active=False)
        self.assertEqual(unknown["status"], "Insufficient evidence")
        self.assertEqual(mismatch["status"], "Does not establish area")

    def test_fall_2025_is_excluded(self):
        post_transition = {**COURSE, "completed_term": ACTIVE_CUTOFF}
        self.assertEqual(
            evaluate_course(post_transition, ("4",), "4", currently_active=True)["status"],
            "Does not establish area",
        )

    def test_policy_cli_preserves_scope_and_input_provenance(self):
        root = Path(__file__).resolve().parents[1]
        result = subprocess.run([sys.executable, "-B", "app.py", "historical"],
                                cwd=root, check=True, capture_output=True, text=True)
        data = json.loads(result.stdout)
        self.assertEqual(set(data["cases"]), {"matching", "missing", "mismatched"})
        self.assertIn("not certification or admission", data["scope"])
        self.assertIn("official", data["cases"]["matching"]["policy"]["provenance"])
        self.assertEqual(len({case["course"]["id"] for case in data["cases"].values()}), 1)


if __name__ == "__main__":
    unittest.main()
