"""Reject misleading response envelopes without opening any network connection."""

from dataclasses import replace
import unittest

from benchmarks.copilot.frontier_client import ProviderResponse, compare_one


VALID = ProviderResponse({
    "model": "gpt-6.2-sol",
    "status": "completed",
    "output": [{"type": "message", "role": "assistant", "status": "completed", "content": [
        {"type": "output_text", "text": '{"disposition":"abstain","answer":"Unknown","citations":[]}'}
    ]}],
    "usage": {"input_tokens": 12, "output_tokens": 10},
}, 75.0)


class FrontierEnvelopeTests(unittest.TestCase):
    def test_malformed_responses_cannot_count_as_valid(self):
        def with_content(content, role="assistant", status="completed"):
            return replace(VALID, body=dict(VALID.body, output=[
                {"type": "message", "role": role, "status": status, "content": content}
            ]))

        valid_text = VALID.body["output"][0]["content"]
        invalid = [
            replace(VALID, latency_ms=float("nan")),
            replace(VALID, body=dict(VALID.body, model="unexpected")),
            with_content([{"type": "output_text", "text": "{}"}]),
            with_content([*valid_text, {"type": "refusal", "refusal": "Unsupported"}]),
            with_content(valid_text, role="user"),
            with_content(valid_text, status="incomplete"),
        ]
        self.assertEqual(compare_one("openai", "Q", submit=lambda *_: VALID).result["disposition"], "abstain")
        for envelope in invalid:
            with self.subTest(body=envelope.body), self.assertRaises(ValueError):
                compare_one("openai", "Q", submit=lambda *_: envelope)
