"""Run unittest with Python line tracing on the explicit live product inventory."""

import dis
import sys
import types
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PRODUCT_PATHS = (
    "app.py",
    "audit.py",
    "copilot/agent.py",
    "copilot/ask.py",
    "copilot/course_eval.py",
    "copilot/ollama.py",
    "copilot/planner_graph.py",
    "copilot/retrieval.py",
    "copilot/verification.py",
    "dev_adapter.py",
    "evaluation.py",
    "evidence.py",
    "fixtures.py",
    "florida.py",
    "historical.py",
    "prediction_bridge.py",
    "retrieval.py",
    "score_release.py",
    "score_typed.py",
    "showcase/export.py",
    "typed_policy.py",
    "typed_scoring.py",
    "versions.py",
)


def executable_lines(code):
    lines = {
        instruction.positions.lineno
        for instruction in dis.get_instructions(code)
        if instruction.positions.lineno and instruction.opname != "RESUME"
    }
    for constant in code.co_consts:
        if isinstance(constant, types.CodeType):
            lines.update(executable_lines(constant))
    return lines


def run_tests():
    suite = unittest.defaultTestLoader.discover(str(ROOT / "tests"))
    return unittest.TextTestRunner(verbosity=2).run(suite)


def main():
    sys.path.insert(0, str(ROOT))
    paths = [ROOT / name for name in PRODUCT_PATHS]
    executed = {str(path): set() for path in paths}

    def record_line(frame, event, arg):
        if event == "line":
            executed[frame.f_code.co_filename].add(frame.f_lineno)
        return record_line

    def trace_product(frame, event, arg):
        if frame.f_code.co_filename in executed:
            return record_line

    previous_trace = sys.gettrace()
    sys.settrace(trace_product)
    try:
        result = run_tests()
    finally:
        sys.settrace(previous_trace)

    hits, total = 0, 0
    for path in paths:
        lines = executable_lines(compile(path.read_bytes(), str(path), "exec"))
        covered = len(lines & executed[str(path)])
        print(f"{path.relative_to(ROOT)}: {covered}/{len(lines)} lines")
        hits += covered
        total += len(lines)
    print(f"Python traced lines: {hits}/{total}")
    if not result.wasSuccessful() or not hits:
        sys.exit(1)


if __name__ == "__main__":
    main()
