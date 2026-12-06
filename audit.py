"""Temporal evidence retrieval and deterministic certification-route evaluation."""

from dataclasses import asdict, dataclass
from datetime import date


@dataclass(frozen=True)
class Edge:
    id: str
    subject: tuple[str, ...]
    predicate: str
    object: str
    effective_from: date
    effective_until: date | None
    source: str
    version: str

    def record(self):
        record = asdict(self)
        record["effective_from"] = self.effective_from.isoformat()
        record["effective_until"] = (
            self.effective_until.isoformat() if self.effective_until else None
        )
        return record


@dataclass(frozen=True)
class Question:
    subject: tuple[str, ...]
    predicate: str
    as_of: date


class EvidenceGraph:
    def __init__(self, edges):
        self.edges = tuple(sorted(edges, key=lambda edge: edge.id))
        self.outgoing = {}
        for edge in self.edges:
            self.outgoing.setdefault((edge.subject, edge.predicate), []).append(edge)

    def retrieve(self, question):
        return [
            edge for edge in self.outgoing.get((question.subject, question.predicate), ())
            if edge.effective_from <= question.as_of
            and (edge.effective_until is None or question.as_of < edge.effective_until)
        ]


def resolve(edges):
    values = {edge.object for edge in edges}
    if not values:
        return None, "missing"
    if len(values) > 1:
        return None, "conflicting"
    return values.pop(), None


def evaluate(receiving_edges, origin_edges, certification, continuity):
    """Evaluate supplied evidence and asserted case facts without doing retrieval."""
    policy, issue = resolve(receiving_edges)
    if issue:
        return "Insufficient evidence", f"Receiving breadth policy is {issue}."
    if policy == "legacy-only":
        if certification == "legacy":
            return "Satisfied", "Receiving policy accepts the stated legacy certification."
        return "Not satisfied", "Receiving policy requires a legacy certification for this route."
    if policy != "calgetc-or-eligible-legacy":
        return "Insufficient evidence", "Receiving breadth policy is unsupported."
    if certification == "calgetc":
        return "Satisfied", "Receiving policy accepts the stated Cal-GETC certification."
    if certification == "none":
        return "Not satisfied", "The case asserts there is no certification."
    origin_rule, issue = resolve(origin_edges)
    if issue:
        return "Insufficient evidence", f"Origin catalog eligibility rule is {issue}."
    if origin_rule != "legacy-if-continuous":
        return "Insufficient evidence", "Origin catalog eligibility rule is unsupported."
    if continuity == "unknown":
        return "Insufficient evidence", "Origin catalog continuity is unknown."
    if continuity == "no":
        return "Not satisfied", "The case fails the origin continuity condition for legacy certification."
    return "Satisfied", "The stated legacy certification and origin continuity meet the receiving breadth route."


def audit(graph, as_of, origin, campus, college, certification, continuity):
    receiving_edges = graph.retrieve(Question((campus, college), "breadth", as_of))
    origin_edges = []

    def catalog_edges():
        # Evaluation consumes catalog evidence only if the receiving policy needs it.
        if certification == "legacy":
            origin_edges.extend(graph.retrieve(Question((origin,), "catalog", as_of)))
        yield from origin_edges

    status, reason = evaluate(receiving_edges, catalog_edges(), certification, continuity)
    return {
        "date": as_of.isoformat(),
        "origin": origin,
        "campus": campus,
        "college": college,
        "certification": certification,
        "continuity": continuity,
        "status": status,
        "reason": reason,
        "evidence": [edge.record() for edge in receiving_edges + origin_edges],
    }
