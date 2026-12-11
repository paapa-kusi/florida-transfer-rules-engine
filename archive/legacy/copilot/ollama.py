"""Talk to an existing local Ollama instance for bounded, reproducible inference."""

import json
from dataclasses import dataclass
from http.client import HTTPException
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener

from score_typed import loads_json


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


@dataclass(frozen=True)
class LocalModel:
    name: str
    digest: str
    timeout: float = 60
    seed: int = 0

    def check_pin(self):
        registry = self._request("tags")
        models = registry.get("models") if isinstance(registry, dict) else None
        if not isinstance(models, list) or any(not isinstance(row, dict) for row in models):
            raise ValueError("Malformed local model inventory")
        if not any(row.get("name") == self.name and row.get("digest") == self.digest for row in models):
            raise ValueError(f"Local model does not match the pinned digest: {self.name}")

    def generate(self, prompt, schema, *, max_tokens=128):
        """Return bounded structured output for validation by the calling tool."""
        self.check_pin()
        result = self._request("generate", {
            "model": self.name,
            "prompt": prompt,
            "format": schema,
            "stream": False,
            "options": {"temperature": 0, "seed": self.seed, "num_predict": max_tokens},
        })
        if not isinstance(result, dict) or not isinstance(result.get("response"), str):
            raise ValueError("Malformed local model response")
        if result.get("done_reason") != "stop":
            raise ValueError("The local model did not finish within its output budget")
        return loads_json(result["response"], max_depth=8)

    def encode(self, texts):
        self.check_pin()
        inputs = list(texts)
        result = self._request("embed", {"model": self.name, "input": inputs, "truncate": False})
        vectors = result.get("embeddings") if isinstance(result, dict) else None
        if not isinstance(vectors, list) or len(vectors) != len(inputs):
            raise ValueError("Malformed local embedding response")
        if not all(isinstance(row, list) and row and all(type(value) in (float, int) for value in row) for row in vectors):
            raise ValueError("Malformed local embedding vector")
        return vectors

    def _request(self, operation, data=None):
        body = None if data is None else json.dumps(data).encode()
        request = Request(
            f"http://127.0.0.1:11434/api/{operation}", body, {"Content-Type": "application/json"}
        )
        limit = 16 * 1024 * 1024
        try:
            with build_opener(ProxyHandler({}), _NoRedirect()).open(request, timeout=self.timeout) as response:
                body = response.read(limit + 1)
        except HTTPException as error:
            raise ValueError("Incomplete local model HTTP response") from error
        if len(body) > limit:
            raise ValueError("Local model response exceeds the byte limit")
        return loads_json(body, max_depth=8)
