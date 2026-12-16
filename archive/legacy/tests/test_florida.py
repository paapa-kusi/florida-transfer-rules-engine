import json
from pathlib import Path
import subprocess
import sys
import unittest

from florida import audit, demo, SNAPSHOT

ROOT = Path(__file__).resolve().parents[1]


class FloridaTest(unittest.TestCase):
    def test_statewide_yes_is_not_admission_to_uf(self):
        result = audit("economics", True, {
            "ECO2013": "A", "ECO2023": "A", "MAC2233": "B", "STA2023": "B",
        }, SNAPSHOT)
        self.assertEqual(result["statewide"]["status"], "Applies")
        self.assertEqual(result["screen"]["status"], "Selected check met")
        self.assertEqual(result["admission"]["status"], "Not determined")

    def test_current_sources_are_not_backdated_or_projected(self):
        for date in ("2026-12-02", "2026-12-04"):
            result = audit("economics", True, {"STA2023": "A"}, date)
            self.assertEqual(result["statewide"]["status"], "Outside verified snapshot")
            self.assertEqual(result["screen"]["status"], "Outside verified snapshot")

    def test_cps_first_lab_is_required_and_state_college_cop_is_not_counted(self):
        result = audit("engineering-cs", True, {
            "MAC2311": "A", "MAC2312": "B", "PHY2048": "C", "PHY2048L": "D", "COP3502C": "A",
        }, SNAPSHOT)
        self.assertEqual(result["screen"]["status"], "Selected check not met")
        self.assertTrue(any("PHY 2048L" in item["label"] for item in result["screen"]["checks"]))
        self.assertFalse(any("COP" in item["label"] for item in result["screen"]["checks"]))

    def test_unknown_is_not_absent_and_alternate_calculus_counts(self):
        records = {"ECO2013": "A", "ECO2023": "B", "MAC2311": "A"}
        self.assertEqual(audit("economics", None, records, SNAPSHOT)["screen"]["status"], "Insufficient evidence")
        records["STA2023"] = "not-completed"
        self.assertEqual(audit("economics", False, records, SNAPSHOT)["screen"]["status"], "Selected check not met")
        records["STA2023"] = "B+"
        self.assertEqual(audit("economics", True, records, SNAPSHOT)["screen"]["status"], "Selected check met")

    def test_econ_published_course_completion_is_not_cps_grade_rule(self):
        rows = dict.fromkeys(("ECO2013", "ECO2023", "MAC2233", "STA2023"), "D")
        self.assertEqual(audit("economics", True, rows, SNAPSHOT)["screen"]["status"], "Selected check met")
        self.assertEqual(audit("economics", True, rows, SNAPSHOT)["admission"]["status"], "Not determined")

    def test_rule_benchmark_has_no_admission_yes(self):
        report = demo()
        self.assertEqual(report["evaluation"]["scope_separated_matches"], report["evaluation"]["cases"])
        self.assertLess(report["evaluation"]["aa_only_matches"], report["evaluation"]["cases"])
        self.assertTrue(all(case["admission"]["status"] == "Not determined" for case in report["cases"].values()))
        self.assertEqual(len(report["sources"]), 5)
        public = report["public_outcomes"]
        self.assertEqual((public["applicants"], public["admitted"], public["enrolled"]), (5870, 2633, 2124))
        self.assertIn("Not a Santa Fe cohort", public["limit"])

    def test_real_policy_cli(self):
        output = subprocess.check_output([sys.executable, "-B", "app.py", "florida"], cwd=ROOT)
        data = json.loads(output)
        self.assertIn("Hypothetical", data["scope"])
        self.assertEqual(data["sources"]["fl-statute-1007-23"]["version"], "2026 Florida Statutes")

    def test_custom_case_uses_its_own_evidence_and_scope(self):
        proc = subprocess.run(
            [sys.executable, "-B", "app.py", "florida-audit", "--program", "engineering-cs",
             "--aa", "yes", "--course", "MAC2311=B-", "--course", "MAC2313=C+",
             "--course", "PHY2048=A-", "--course", "PHY2048L=unknown"],
            cwd=ROOT, check=True, capture_output=True, text=True,
        )
        report = json.loads(proc.stdout)
        self.assertEqual(report["statewide"]["status"], "Applies")
        self.assertEqual(report["screen"]["status"], "Insufficient evidence")
        self.assertEqual(report["admission"]["status"], "Not determined")
        self.assertEqual(report["input"]["courses"]["MAC2313"], "C+")
        self.assertIsNone(report["input"]["courses"]["PHY2048L"])
        self.assertIn("uf-cise-cps", report["sources"])
        self.assertNotIn("uf-clas-economics", report["sources"])

    def test_custom_case_rejects_invalid_malformed_and_duplicate_facts(self):
        base = [sys.executable, "-B", "app.py", "florida-audit", "--program", "economics", "--aa", "unknown"]
        for facts, message in (
            (["STA2023=B", "STA2023=A"], "duplicate fact for STA2023"),
            (["PHY2048=B"], "outside the economics screen"),
            (["STA2023=90"], "unsupported grade"),
            (["STA2023"], "expected CODE=GRADE"),
        ):
            with self.subTest(facts=facts):
                params = [piece for fact in facts for piece in ("--course", fact)]
                proc = subprocess.run(base + params, cwd=ROOT, capture_output=True, text=True)
                self.assertEqual(proc.returncode, 2)
                self.assertEqual(proc.stdout, "")
                self.assertIn(message, proc.stderr)
