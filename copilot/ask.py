"""Answer one explicitly typed Florida policy question with local evidence proposals."""

import argparse
import json
from pathlib import Path
import sys

from copilot.agent import answer_policy
from copilot.ollama import LocalModel
from score_typed import loads_json
from typed_policy import FactRecord, default_registry

MODEL = "qwen2.5-coder:3b"
MODEL_DIGEST = "f72c60cabf6237b07f6e632b2c48d533cef25eda2efbd34bed21c5e9c01e6225"
SELECTION = {
    "type": "object",
    "properties": {"clause_id": {"type": ["string", "null"]}},
    "required": ["clause_id"],
    "additionalProperties": False,
}


def answer(raw, model):
    fact = FactRecord.from_json(loads_json(raw))
    registry = default_registry()
    passages = {
        clause.clause_id: clause.summary
        for clause in registry.clauses
        if (clause.scope, clause.subject) == (fact.scope, fact.subject)
        and clause.source_observed_date <= fact.effective_cutoff
    }
    return answer_policy(lambda prompt: model.generate(prompt, SELECTION), passages, fact, registry)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fact", type=Path, help="One typed fact JSON document")
    args = parser.parse_args(argv)
    try:
        result = answer(args.fact.read_bytes(), LocalModel(MODEL, MODEL_DIGEST))
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.exit(2, f"Invalid typed question: {error}\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    sys.exit(main())
