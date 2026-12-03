import unittest

from retrieval import demo, lexical_rank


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
