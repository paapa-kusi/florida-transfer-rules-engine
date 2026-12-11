import unittest

from retrieval import demo, lexical_rank, scoped


class RetrievalBoundaries(unittest.TestCase):
    def test_exact_and_abstention(self):
        scores = demo()["scores"]
        self.assertEqual(scores["scoped"], {"exact": 6, "nonauthoritative_promotions": 0, "failed_abstentions": 0})
        self.assertEqual(scores["bm25"], {"exact": 2, "nonauthoritative_promotions": 4, "failed_abstentions": 2})
        self.assertEqual(lexical_rank(""), [])

    def test_context_is_not_authority(self):
        by_id = {case["id"]: case["scoped"] for case in demo()["cases"]}
        self.assertEqual(by_id["irsc-limited"]["applicable"], by_id["valencia-limited"]["applicable"])
        self.assertNotEqual(by_id["irsc-limited"]["context_only"], by_id["valencia-limited"]["context_only"])
        self.assertEqual(by_id["rollout-unknown"]["applicable"], [])
        self.assertEqual(by_id["rollout-unknown"]["context_only"], ["ucf-board-2025", "irsc-launch"])
        self.assertEqual(by_id["engineering-mismatch"]["applicable"], [])

    def test_current_limited_access_missing_origin_is_context_only(self):
        for origin_fields in ({}, {"origin": None}, {"origin": ""}):
            with self.subTest(origin_fields=origin_fields):
                result = scoped({
                    "lane": "directconnect", "term": "dec-2026",
                    "stage": "limited-access", **origin_fields,
                })
                self.assertEqual(result["applicable"], [])
                self.assertEqual(result["context_only"], ["ucf-guarantee"])
                self.assertIn("context only", result["explanation"])
                self.assertIn("route eligibility and program admission are not determined", result["explanation"])
                self.assertNotIn("board decision and launch", result["explanation"])

    def test_current_limited_access_unsupported_origin_is_context_only(self):
        result = scoped({
            "lane": "directconnect", "term": "dec-2026",
            "stage": "limited-access", "origin": "unsupported-college",
        })
        self.assertEqual(result["applicable"], [])
        self.assertEqual(result["context_only"], ["ucf-guarantee"])
        self.assertIn("context only", result["explanation"])
        self.assertIn("outside this retrieval slice's supported origin scope", result["explanation"])
        self.assertIn("route eligibility and program admission are not determined", result["explanation"])
        self.assertNotIn("board decision and launch", result["explanation"])
