import unittest

from copilot.agent import choose_evidence


class AgentTests(unittest.TestCase):
    def test_model_cannot_add_a_claim_or_reference_unoffered_evidence(self):
        for response in (
            {"clause_id": "made-up"},
            {"clause_id": "A", "answer": "Credit is guaranteed"},
            {"clause_id": {"command": "publish"}},
        ):
            with self.subTest(response=response):
                self.assertIsNone(choose_evidence(lambda _: response, "Question?", {"A": "Evidence"}))

    def test_answer_can_select_only_an_offered_clause(self):
        self.assertEqual(
            choose_evidence(lambda _: {"clause_id": "A"}, "Question?", {"A": "Evidence"}), "A"
        )

    def test_verified_multi_clause_result_needs_all_controlling_passages(self):
        from unittest.mock import patch

        from copilot.agent import answer_policy

        result = {
            "scope": "RESTRICTED_MAJOR",
            "subject": "UF CLAS CS",
            "modality": "RESIDENTIAL",
            "question": "REQUIRED_COURSE_CHECKLIST",
            "term_kind": "APPLICATION",
            "target_term": "Spring 2027",
            "status": "verified",
            "decision": "MET",
            "reason": None,
            "citations": [{"clause_id": "course-list"}, {"clause_id": "term-rule"}],
            "explanation": "The checklist is met.",
            "qualifiers": [],
        }
        with patch("copilot.agent.verify_policy", return_value=result):
            answer = answer_policy(
                lambda _: {"clause_id": "course-list"}, {"course-list": "Checklist"}, None, None
            )
        self.assertEqual(answer["status"], "abstain")
        self.assertEqual(answer["citations"], [])

    def test_provider_failure_abstains(self):
        def unavailable(_):
            raise TimeoutError

        self.assertIsNone(choose_evidence(unavailable, "Question?", {"A": "Evidence"}))
