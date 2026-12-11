"""Check that a malformed response cannot earn disposition credit."""

import unittest

from benchmarks.copilot.score_baseline_disposition import _project_attempt


class DispositionProjectionTests(unittest.TestCase):
    def test_malformed_answer_or_citations_are_rejected(self):
        for output in (
            {"disposition": "answer", "answer": None, "citations": []},
            {"disposition": "answer", "answer": "Supported once reviewed", "citations": {}},
        ):
            with self.subTest(output=output), self.assertRaisesRegex(ValueError, "Invalid attempt"):
                _project_attempt({"latency_seconds": 0.1, "output": output, "failure": None})
