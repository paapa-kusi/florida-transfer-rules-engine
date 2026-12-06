"""Trace documented course dependencies within one reviewed catalog scope."""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass


@dataclass(frozen=True)
class Trace:
    edges: tuple[tuple[str, str], ...]
    unknown: tuple[str, ...]


def trace(rules: Mapping[str, Sequence[str]], target: str) -> Trace:
    """Return reachable published dependencies and courses with no reviewed rule.

    The union includes alternatives. It expresses evidence, without choosing a
    branch, verifying coursework, or certifying registration eligibility.
    """
    pending = [target]
    visited = set()
    edges = set()
    unknown = set()
    while pending:
        course = pending.pop()
        if course in visited:
            continue
        visited.add(course)
        prerequisites = rules.get(course)
        if prerequisites is None:
            unknown.add(course)
            continue
        edges.update((course, prerequisite) for prerequisite in prerequisites)
        pending.extend(prerequisites)
    return Trace(tuple(sorted(edges)), tuple(sorted(unknown)))
