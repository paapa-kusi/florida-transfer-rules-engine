import unittest
import versions


class VersionTests(unittest.TestCase):
    def test_public_policy_regressions(self):
        payload = versions.demo()
        scores = payload["evaluation"]
        self.assertEqual(scores["qualified"], {
            "exact": len(payload["cases"]), "wrong_route_claims": 0, "version_leaks": 0,
        })
        self.assertLess(scores["latest_only"]["exact"], scores["qualified"]["exact"])
        self.assertGreater(scores["latest_only"]["wrong_route_claims"], 0)
        self.assertGreater(scores["latest_only"]["version_leaks"], 0)
        for case in payload["cases"].values():
            for answer in case["outputs"].values():
                self.assertEqual(answer["admission"]["status"], "Not determined")

    def test_single_fact_change(self):
        same_facts = ("missing", "complete")
        self.assertEqual(versions.audit(versions.clas("fall-2026", *same_facts))["screen"]["status"], "Transition review")
        self.assertEqual(versions.audit(versions.clas("spring-2027", *same_facts))["screen"]["status"], "Selected check not met")

    def test_current_operational_note_not_generalized(self):
        candidate = "as-articulated"
        self.assertEqual(versions.audit(versions.ucf("dec-2026", "irsc", candidate))["route"]["status"], "Credential outside documented route")
        self.assertEqual(versions.audit(versions.ucf("dec-2026", "valencia", candidate))["route"]["status"], "Institution route documented")
        self.assertEqual(versions.audit(versions.ucf("fall-2025", "irsc", candidate))["route"]["status"], "Unknown policy version")
