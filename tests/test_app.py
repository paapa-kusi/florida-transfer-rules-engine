import json
from pathlib import Path
import subprocess
import sys
import unittest

import app


ROOT = Path(__file__).resolve().parents[1]


class EntryPointTest(unittest.TestCase):
    def cli(self, *args):
        return subprocess.run(
            [sys.executable, str(ROOT / "app.py"), *args],
            capture_output=True, text=True, cwd=ROOT,
        )

    def test_exposes_a_callable_entry_point(self):
        self.assertTrue(callable(app.main))

    def test_demo_covers_outcomes_boundary_and_scope(self):
        result = self.cli("demo")
        self.assertEqual(result.returncode, 0, result.stderr)
        demo = json.loads(result.stdout)
        audits = demo["audits"]
        expected = {
            "before": ("Satisfied", ["breadth-old"]),
            "legacy-college-before": ("Insufficient evidence", []),
            "boundary": ("Not satisfied", ["breadth-new", "origin-scheme"]),
            "continuity": ("Satisfied", ["breadth-new", "origin-scheme"]),
            "new-certification": ("Satisfied", ["breadth-new"]),
            "unknown-continuity": ("Insufficient evidence", ["breadth-new", "origin-scheme"]),
            "missing-origin": ("Insufficient evidence", ["breadth-new"]),
            "conflict": ("Insufficient evidence", ["breadth-alternate", "breadth-new"]),
            "other-campus": ("Insufficient evidence", []),
            "other-college": ("Insufficient evidence", []),
            "legacy-college": ("Satisfied", ["breadth-legacy-college"]),
        }
        self.assertEqual(set(audits), set(expected))
        for name, (status, ids) in expected.items():
            with self.subTest(name=name):
                self.assertEqual(audits[name]["status"], status)
                self.assertEqual([edge["id"] for edge in audits[name]["evidence"]], ids)
        self.assertEqual(result.stdout, self.cli("demo").stdout)

    def test_demo_receiving_college_swap_before_boundary(self):
        result = self.cli("demo")
        self.assertEqual(result.returncode, 0, result.stderr)
        demo = json.loads(result.stdout)
        self.assertIn("do not represent actual institutional policy", demo["notice"])
        first = demo["audits"]["before"]
        second = demo["audits"]["legacy-college-before"]
        facts = {
            "date": "2025-08-31",
            "origin": "SMC",
            "campus": "Berkeley",
            "certification": "legacy",
            "continuity": "no",
        }
        for audit in (first, second):
            self.assertEqual({field: audit[field] for field in facts}, facts)
        self.assertEqual(first["college"], "Letters-and-Science")
        self.assertEqual(first["status"], "Satisfied")
        self.assertEqual([
            (edge["id"], edge["subject"], edge["source"], edge["version"])
            for edge in first["evidence"]
        ], [("breadth-old", ["Berkeley", "Letters-and-Science"], "synthetic:fixtures.py", "1")])
        self.assertEqual(second["college"], "Legacy-college")
        self.assertEqual(second["status"], "Insufficient evidence")
        self.assertEqual(second["reason"], "Receiving breadth policy is missing.")
        self.assertEqual(second["evidence"], [])

    def test_legacy_audit_uses_only_the_selected_colleges_rule(self):
        args = ("audit", "--date", "2025-09-01", "--certification", "legacy",
                "--continuity", "unknown", "--college")
        audits = {}
        for college in ("Letters-and-Science", "Legacy-college"):
            result = self.cli(*args, college)
            self.assertEqual(result.returncode, 0, result.stderr)
            audits[college] = json.loads(result.stdout)

        first = audits["Letters-and-Science"]
        second = audits["Legacy-college"]
        for field in ("date", "origin", "campus", "certification", "continuity"):
            self.assertEqual(first[field], second[field], field)
        for college, audit, status, evidence in (
            ("Letters-and-Science", first, "Insufficient evidence", [
                ("breadth-new", ["Berkeley", "Letters-and-Science"], "synthetic:fixtures.py", "2"),
                ("origin-scheme", ["SMC"], "synthetic:fixtures.py", "1"),
            ]),
            ("Legacy-college", second, "Satisfied", [
                ("breadth-legacy-college", ["Berkeley", "Legacy-college"], "synthetic:fixtures.py", "1"),
            ]),
        ):
            with self.subTest(college=college):
                self.assertEqual(audit["college"], college)
                self.assertEqual(audit["status"], status)
                self.assertEqual([
                    (edge["id"], edge["subject"], edge["source"], edge["version"])
                    for edge in audit["evidence"]
                ], evidence)

    def test_retrieval_comparison_uses_shared_labels(self):
        result = self.cli("compare")
        self.assertEqual(result.returncode, 0, result.stderr)
        comparison = json.loads(result.stdout)
        self.assertEqual(len(comparison["questions"]), 5)
        self.assertEqual(comparison["exact_matches"], {"graph": 5, "keyword": 1})
        for row in comparison["questions"].values():
            self.assertEqual(row["graph"], row["expected"])

    def test_audit_entry_point_and_invalid_input(self):
        args = ("audit", "--date", "2025-09-01", "--certification", "legacy")
        result = self.cli(*args, "--continuity", "yes")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["status"], "Satisfied")
        invalid = self.cli("audit", "--date", "2025-02-30", "--certification", "legacy")
        self.assertEqual(invalid.returncode, 2)
        self.assertIn("invalid", invalid.stderr)
        self.assertEqual(invalid.stdout, "")

    def test_provenance_and_conflict_expiration(self):
        result = self.cli("audit", "--date", "2025-10-02", "--certification", "calgetc")
        self.assertEqual(result.returncode, 0, result.stderr)
        audit = json.loads(result.stdout)
        self.assertEqual(audit["status"], "Satisfied")
        self.assertEqual(audit["evidence"], [{
            "id": "breadth-new",
            "subject": ["Berkeley", "Letters-and-Science"],
            "predicate": "breadth",
            "object": "calgetc-or-eligible-legacy",
            "effective_from": "2025-09-01",
            "effective_until": None,
            "source": "synthetic:fixtures.py",
            "version": "2",
        }])

    def test_explicit_absence_and_missing_receiving_period(self):
        for as_of, status in (
            ("2025-09-01", "Not satisfied"),
            ("2024-12-31", "Insufficient evidence"),
        ):
            with self.subTest(as_of=as_of):
                result = self.cli("audit", "--date", as_of, "--certification", "none")
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(json.loads(result.stdout)["status"], status)
