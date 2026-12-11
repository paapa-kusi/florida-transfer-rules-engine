"""Prepare paired frontier QA request payloads and estimate their budget locally."""

import argparse
from decimal import Decimal
from hashlib import sha256
import json

from benchmarks.copilot.run_qa import SCHEMA

MAX_OUTPUT = 384
BUDGETED_INPUT = 1280
PROVIDERS = {
    "openai": ("https://api.openai.com/v1/responses", "gpt-6.2-sol"),
    "anthropic": ("https://api.anthropic.com/v1/messages", "claude-opus-5-5"),
}


def _openai(prompt, schema, model):
    return {
        "model": model,
        "input": [{"role": "user", "content": prompt}],
        "text": {"format": {"type": "json_schema", "name": "transfer_response", "strict": True, "schema": schema}},
        "max_output_tokens": MAX_OUTPUT,
        "reasoning": {"effort": "low"},
        "store": False,
    }


def _anthropic(prompt, schema, model):
    return {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "output_config": {"format": {"type": "json_schema", "schema": schema}, "effort": "low"},
        "max_tokens": MAX_OUTPUT,
    }


def request_body(provider, prompt, schema=SCHEMA):
    endpoint, model = PROVIDERS[provider]
    builders = {"openai": _openai, "anthropic": _anthropic}
    return endpoint, builders[provider](prompt, schema, model)


def estimate(questions, repeats):
    if type(questions) is not int or not 1 <= questions <= 400 or type(repeats) is not int or not 1 <= repeats <= 3:
        raise ValueError("budget is bounded to 1–400 questions and 1–3 repetitions")
    calls = questions * repeats * 2 * len(PROVIDERS)
    estimated_cost = Decimal(calls * (4 * BUDGETED_INPUT + 20 * MAX_OUTPUT)) / 1_000_000
    return {
        "questions": questions,
        "repeats": repeats,
        "mode_count": 2,
        "calls": calls,
        "cost_usd": str(estimated_cost.quantize(Decimal("0.01"))),
        "cost_basis": "estimate",
        "rates_per_million": {"input": 4, "output": 20},
        "budgeted_tokens": {"input": BUDGETED_INPUT, "output": MAX_OUTPUT},
        "models": {name: params[1] for name, params in PROVIDERS.items()},
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--questions", type=int, default=400)
    parser.add_argument("--repeats", type=int, default=3)
    args = parser.parse_args()
    result = estimate(args.questions, args.repeats)
    request_shapes = {
        provider: request_body(provider, "Public, rights-cleared question text will be supplied after approval.")
        for provider in PROVIDERS
    }
    result["request_shape_sha256"] = sha256(json.dumps(request_shapes, sort_keys=True).encode()).hexdigest()
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
