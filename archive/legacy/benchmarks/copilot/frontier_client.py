"""Validate frontier QA response envelopes for a separately authorized transport."""

from dataclasses import dataclass
from math import isfinite
from typing import Callable

from benchmarks.copilot.frontier import MAX_OUTPUT, request_body
from benchmarks.copilot.run_qa import _valid_result
from score_typed import loads_json


@dataclass(frozen=True)
class ProviderResponse:
    body: dict
    latency_ms: float


@dataclass(frozen=True)
class Answer:
    model: str
    result: dict
    usage: dict
    latency_ms: float


def _openai_text(body):
    if body.get("status") != "completed":
        raise ValueError("OpenAI response incomplete or refused")
    messages = [item for item in body.get("output", ()) if item.get("type") != "reasoning"]
    if len(messages) != 1 or not _complete_assistant_message(messages[0]):
        raise ValueError("expected one complete assistant message")
    return _only_text(messages[0]["content"], "output_text")


def _complete_assistant_message(message):
    return (message.get("type"), message.get("role"), message.get("status")) == ("message", "assistant", "completed")


def _anthropic_text(body):
    if body.get("stop_reason") != "end_turn" or body.get("role") != "assistant":
        raise ValueError("Claude response incomplete or refused")
    return _only_text(body["content"], "text")


def _only_text(content, text_type):
    if not isinstance(content, list) or len(content) != 1 or content[0].get("type") != text_type:
        raise ValueError("expected only one structured output block")
    return content[0]["text"]


def _usage(body):
    usage = body["usage"]
    counts = (usage["input_tokens"], usage["output_tokens"])
    if any(type(value) is not int or value < 0 for value in counts) or counts[1] > MAX_OUTPUT:
        raise ValueError("provider usage does not match the output budget")
    return usage


def _parse_body(provider, response, expected_model):
    duration = response.latency_ms
    if type(duration) not in (int, float) or not isfinite(duration) or duration < 0:
        raise ValueError("provider latency must be finite and nonnegative")
    parsers = {"openai": _openai_text, "anthropic": _anthropic_text}
    try:
        text = parsers[provider](response.body)
        model, usage = response.body["model"], _usage(response.body)
    except (AttributeError, KeyError, TypeError) as error:
        raise ValueError("invalid provider response envelope") from error
    if model != expected_model or not isinstance(text, str):
        raise ValueError("provider returned unexpected model or output")
    result = loads_json(text, max_depth=8)
    if not _valid_result(result):
        raise ValueError("provider output does not match the QA schema")
    return Answer(model, result, usage, duration)


def compare_one(provider, prompt, *, submit: Callable[[str, dict], ProviderResponse]):
    """Submit one preapproved case without any implicit credential or HTTP handling."""
    endpoint, payload = request_body(provider, prompt)
    response = submit(endpoint, payload)
    return _parse_body(provider, response, payload["model"])
