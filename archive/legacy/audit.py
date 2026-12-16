"""Temporal evidence retrieval and deterministic certification-route evaluation."""

from dataclasses import asdict, dataclass
from datetime import date

from evidence import ANY, decide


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
    if len(values) == 1:
        return values.pop(), None
    return None, "conflicting" if values else "missing"


def evaluate(receiving_edges, origin_edges, certification, continuity):
    """Evaluate supplied evidence and asserted case facts without doing retrieval."""
    policy, issue = resolve(receiving_edges)
    if issue:
        return "Insufficient evidence", f"Receiving breadth policy is {issue}."
    verdict = decide((
        (("legacy-only", "legacy"), ("Satisfied", "Receiving policy accepts the stated legacy certification.")),
        (("legacy-only", ANY), ("Not satisfied", "Receiving policy requires a legacy certification for this route.")),
        (("calgetc-or-eligible-legacy", "calgetc"), ("Satisfied", "Receiving policy accepts the stated Cal-GETC certification.")),
        (("calgetc-or-eligible-legacy", "none"), ("Not satisfied", "The case asserts there is no certification.")),
        (("calgetc-or-eligible-legacy", ANY), None),
        ((ANY, ANY), ("Insufficient evidence", "Receiving breadth policy is unsupported.")),
    ), policy, certification)
    if verdict is not None:
        return verdict
    origin_rule, issue = resolve(origin_edges)
    return decide((
        ((True, ANY, ANY), ("Insufficient evidence", f"Origin catalog eligibility rule is {issue}.")),
        ((False, False, ANY), ("Insufficient evidence", "Origin catalog eligibility rule is unsupported.")),
        ((False, True, "unknown"), ("Insufficient evidence", "Origin catalog continuity is unknown.")),
        ((False, True, "no"), ("Not satisfied", "The case fails the origin continuity condition for legacy certification.")),
        ((False, True, ANY), ("Satisfied", "The stated legacy certification and origin continuity meet the receiving breadth route.")),
    ), bool(issue), origin_rule == "legacy-if-continuous", continuity)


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
