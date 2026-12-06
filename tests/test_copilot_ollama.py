import unittest
from http.client import IncompleteRead
from unittest.mock import patch
from urllib.request import Request

from copilot.agent import choose_evidence
from copilot.ollama import LocalModel, _NoRedirect


class LocalModelTests(unittest.TestCase):
    def test_inference_checks_digest_before_using_model(self):
        model = LocalModel("model", "expected")
        with patch.object(LocalModel, "_request", return_value={
            "models": [{"name": "model", "digest": "other"}]
        }) as request:
            with self.assertRaisesRegex(ValueError, "pinned digest"):
                model.generate("question", {})
        request.assert_called_once_with("tags")

    def test_invalid_provider_envelopes_are_unusable(self):
        model = LocalModel("model", "digest")
        for malformed in ([], {"done_reason": "stop", "response": None}):
            with self.subTest(response=malformed), patch.object(
                LocalModel, "_request", side_effect=[
                    {"models": [{"name": "model", "digest": "digest"}]}, malformed
                ]
            ):
                self.assertIsNone(choose_evidence(lambda prompt: model.generate(prompt, {}), "Q", {"A": "Text"}))

    def test_loopback_inference_does_not_follow_a_redirect(self):
        initial = Request("http://127.0.0.1:11434/api/generate")
        redirected = _NoRedirect().redirect_request(initial, None, 307, "redirect", {}, "https://example.com")
        self.assertIsNone(redirected)

    def test_invalid_model_inventory_does_not_escape_proposal_boundary(self):
        model = LocalModel("model", "digest")
        for invalid in ([], {"models": None}, {"models": [None]}):
            with self.subTest(inventory=invalid), patch.object(
                LocalModel, "_request", return_value=invalid
            ):
                self.assertIsNone(choose_evidence(lambda prompt: model.generate(prompt, {}), "Q", {"A": "Text"}))

    def test_incomplete_http_response_fails_closed(self):
        with patch("copilot.ollama.build_opener") as opener:
            opener.return_value.open.side_effect = IncompleteRead(b'{"models":')
            model = LocalModel("model", "digest")
            self.assertIsNone(choose_evidence(lambda prompt: model.generate(prompt, {}), "Q", {"A": "Text"}))
