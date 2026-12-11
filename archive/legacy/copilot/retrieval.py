"""Rank clause text within explicit catalog scope using a local corpus."""

from collections import Counter, defaultdict
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import date
import math
import re
from typing import Protocol


@dataclass(frozen=True)
class Scope:
    institution: str
    program: str
    catalog_year: str


@dataclass(frozen=True)
class Provenance:
    source_id: str
    source_url: str
    section: str
    observed_at: str | None
    source_sha256: str


@dataclass(frozen=True)
class Clause:
    clause_id: str
    scope: Scope
    text: str
    provenance: Provenance


@dataclass(frozen=True)
class Hit:
    clause: Clause
    score: float


class Embedder(Protocol):
    """Batch encoder for a model supplied by the caller."""

    def encode(self, texts: Sequence[str]) -> Iterable[Iterable[float]]: ...


def _tokens(text: str) -> list[str]:
    return re.findall(r"[^\W_]+", text.casefold())


def _valid_catalog_year(value: str) -> bool:
    match = re.fullmatch(r"([0-9]{4})(?:-([0-9]{4}))?", value)
    if match is None:
        return False
    first, second = match.groups()
    start = int(first)
    return start > 0 and (second is None or int(second) == start + 1)


def _observation_date(value: str | None) -> date | None:
    if not isinstance(value, str):
        return None
    try:
        observed = date.fromisoformat(value)
    except ValueError:
        return None
    return observed if observed.isoformat() == value else None


def _rank(scores: dict[Clause, float]) -> list[Hit]:
    ranked = sorted(scores.items(), key=lambda item: (-item[1], item[0].clause_id))
    return [Hit(clause, score) for clause, score in ranked if score > 0]


def _bm25(clauses: Sequence[Clause], terms: Sequence[str]) -> list[Hit]:
    tokens = [_tokens(clause.text) for clause in clauses]
    average_length = sum(map(len, tokens)) / len(tokens)
    if not average_length:
        return []
    document_frequency = Counter(word for doc in tokens for word in set(doc))
    inverse_frequency = {
        term: math.log1p((len(tokens) - frequency + 0.5) / (frequency + 0.5))
        for term, frequency in document_frequency.items()
    }
    scores = {}
    for clause, doc in zip(clauses, tokens):
        frequencies = Counter(doc)
        norm = 1.2 * (0.25 + 0.75 * len(doc) / average_length)
        scores[clause] = sum(
            inverse_frequency[term] * frequencies[term] * 2.2 / (frequencies[term] + norm)
            for term in terms if frequencies[term]
        )
    return _rank(scores)


def _unit_vector(values: Iterable[float]) -> tuple[float, ...]:
    vector = tuple(map(float, values))
    length = math.hypot(*vector)
    if not vector or not math.isfinite(length):
        raise ValueError("embedder returned an empty or non-finite vector")
    return tuple(value / length for value in vector) if length else vector


def _dense(clauses: Sequence[Clause], query: str, embedder: Embedder | None) -> list[Hit]:
    if embedder is None:
        raise ValueError("dense and hybrid retrieval require a local embedder")
    vectors = [_unit_vector(vector) for vector in embedder.encode([query, *(clause.text for clause in clauses)])]
    if len(vectors) != len(clauses) + 1:
        raise ValueError("embedder must return one vector per input")
    query_vector, *documents = vectors
    scores = {
        clause: math.fsum(left * right for left, right in zip(query_vector, document, strict=True))
        for clause, document in zip(clauses, documents)
    }
    return _rank(scores)


def _fuse(*rankings: list[Hit]) -> list[Hit]:
    scores: dict[Clause, float] = defaultdict(float)
    for ranking in rankings:
        for position, hit in enumerate(ranking, 1):
            scores[hit.clause] += 1 / (60 + position)
    return _rank(scores)


class Retriever:
    """Rank candidate evidence from exactly one institution, program, and catalog year."""

    def __init__(self, clauses: Iterable[Clause], *, embedder: Embedder | None = None):
        self._embedder = embedder
        self._by_scope: dict[Scope, list[tuple[Clause, date]]] = defaultdict(list)
        seen_ids: set[str] = set()
        for clause in sorted(clauses, key=lambda record: record.clause_id):
            if clause.clause_id in seen_ids:
                raise ValueError(f"duplicate clause ID: {clause.clause_id}")
            seen_ids.add(clause.clause_id)
            observed = _observation_date(clause.provenance.observed_at)
            if observed is not None:
                self._by_scope[clause.scope].append((clause, observed))

    def search(
        self,
        query: str,
        scope: Scope,
        *,
        method: str = "bm25",
        limit: int = 5,
        assessment_cutoff: str | None = None,
    ) -> list[Hit]:
        """Return ranked evidence candidates.

        The optional cutoff includes ISO observation dates through that day.
        Use it to exclude evidence observed too late for an assessment.
        Observation dates give no information about when policy took effect.
        """
        if method not in {"bm25", "dense", "hybrid"}:
            raise ValueError(f"unknown retrieval method: {method}")
        cutoff = _observation_date(assessment_cutoff)
        if assessment_cutoff is not None and cutoff is None:
            raise ValueError("assessment cutoff must be an ISO calendar date")
        terms = sorted(set(_tokens(query)))
        if not terms or limit <= 0:
            return []
        clauses = self._candidates(scope, cutoff or date.max)
        if not clauses:
            return []
        return self._rank_candidates(clauses, query, terms, method)[:limit]

    def _candidates(self, scope: Scope, cutoff: date) -> list[Clause]:
        if not (scope.institution.strip() and scope.program.strip() and _valid_catalog_year(scope.catalog_year)):
            return []
        return [clause for clause, observed in self._by_scope.get(scope, ()) if observed <= cutoff]

    def _rank_candidates(self, clauses, query, terms, method):
        if method == "bm25":
            return _bm25(clauses, terms)
        semantic = _dense(clauses, query, self._embedder)
        if method == "dense":
            return semantic
        return _fuse(_bm25(clauses, terms), semantic)
