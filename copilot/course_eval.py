"""Audit a frozen course-matching cohort and compare blind local rankers."""

from collections import defaultdict
from collections.abc import Callable, Sequence
from dataclasses import asdict, dataclass
from hashlib import sha256
import json
import math
import random
import re
from statistics import fmean
from time import perf_counter_ns
from unicodedata import normalize
from urllib.parse import urlsplit

from copilot.retrieval import (
    Clause, Embedder, Provenance, Scope as RetrievalScope, _bm25, _dense, _fuse,
    _observation_date, _tokens, _valid_catalog_year,
)
from score_typed import _percentile


@dataclass(frozen=True)
class Artifact:
    artifact_id: str
    source_url: str
    version: str
    sha256: str
    available_on: str
    processing_right: str
    rights_url: str


@dataclass(frozen=True)
class Course:
    course_id: str
    catalog_code: str
    institution: str
    catalog_year: str
    family: str
    title: str
    description: str
    credits: str | None
    artifact_id: str


@dataclass(frozen=True)
class Scope:
    institution: str
    catalog_year: str
    program: str


@dataclass(frozen=True)
class CourseQuery:
    query_id: str
    split: str
    course_id: str
    target: Scope
    candidate_ids: tuple[str, ...]
    equivalent_ids: tuple[str, ...]
    label_kind: str
    evidence_artifact_id: str
    evidence_locator: str
    cutoff: str


@dataclass(frozen=True)
class Benchmark:
    artifacts: tuple[Artifact, ...]
    courses: tuple[Course, ...]
    queries: tuple[CourseQuery, ...]
    data_kind: str


@dataclass(frozen=True)
class Audit:
    digest: str
    dev_count: int
    holdout_count: int
    positive_family_count: int
    no_equivalent_count: int


@dataclass(frozen=True)
class Ranking:
    indices: tuple[int, ...]
    no_equivalent: bool | None = None


Ranker = Callable[[str, Sequence[str]], Ranking]
PairScorer = Callable[[str, Sequence[str]], Sequence[float]]


@dataclass(frozen=True)
class Method:
    name: str
    rank: Ranker
    pin: str


_CODE = re.compile(r"\b[A-Z]{2,5}[\s-]*[0-9]{4}(?:[A-Z])?\b", re.IGNORECASE | re.ASCII)
_METRICS = ("p_at_1", "mrr", "r_at_5")


def _key(value):
    return " ".join(normalize("NFKC", value).casefold().split())


def _unique_index(rows, key):
    result = {getattr(row, key): row for row in rows}
    if len(result) != len(rows) or any(not value.strip() for value in result):
        raise ValueError(f"expected unique, nonblank {key} values")
    return result


def _is_https(value):
    url = urlsplit(value)
    return url.scheme == "https" and bool(url.hostname) and url.username is None


def _validate_artifact(artifact):
    if artifact.processing_right != "allowed" or not _is_https(artifact.rights_url):
        raise ValueError(f"processing rights are unverified for {artifact.artifact_id}")
    if not (_is_https(artifact.source_url) and artifact.version.strip()
            and re.fullmatch(r"[a-f0-9]{64}", artifact.sha256) and _observation_date(artifact.available_on)):
        raise ValueError(f"incomplete artifact provenance for {artifact.artifact_id}")


def _blind_text(course):
    raw = normalize("NFKC", f"{course.title}\n{course.description}")
    code_parts = re.findall(r"[^\W_]+", normalize("NFKC", course.catalog_code))
    code = r"[\s-]*".join(map(re.escape, code_parts))
    if code:
        raw = re.sub(rf"\b{code}\b", " ", raw, flags=re.IGNORECASE)
    return _CODE.sub(" ", raw).strip()


def _model_text(course):
    content = _blind_text(course)
    return f"{content}\nCredits: {course.credits}" if course.credits else content


def _validate_course(course, artifacts):
    if not all(value.strip() for value in (course.catalog_code, course.institution, course.family, course.title, course.description)):
        raise ValueError(f"incomplete course metadata for {course.course_id}")
    if not (_valid_catalog_year(course.catalog_year) and course.artifact_id in artifacts):
        raise ValueError(f"invalid catalog year or artifact reference for {course.course_id}")
    if course.credits is not None and not re.fullmatch(r"\d{1,2}(?:\.\d{1,2})?", course.credits):
        raise ValueError(f"credits must be a plain decimal for {course.course_id}")
    if not _tokens(_blind_text(course)):
        raise ValueError(f"empty model text for {course.course_id}")


def _compatible_label(query):
    if query.label_kind == "reviewed-positive":
        return bool(query.equivalent_ids)
    return query.label_kind == "explicit-no-equivalent" and not query.equivalent_ids


def _validate_label(query):
    if not _compatible_label(query):
        raise ValueError(f"expected reviewed-positive or explicit-no-equivalent label for {query.query_id}")
    if len(set(query.equivalent_ids)) != len(query.equivalent_ids):
        raise ValueError(f"duplicate equivalent IDs for {query.query_id}")
    if not set(query.equivalent_ids) <= set(query.candidate_ids):
        raise ValueError(f"equivalent IDs absent from the candidate pool for {query.query_id}")
    if not query.evidence_locator.strip():
        raise ValueError(f"required evidence locator is blank for {query.query_id}")


def _pool(query, courses):
    candidates = query.candidate_ids
    if len(set(candidates)) != len(candidates) or len(candidates) < 6:
        raise ValueError(f"expected at least six distinct candidates for {query.query_id}")
    if query.course_id in candidates or not {query.course_id, *candidates} <= courses.keys():
        raise ValueError(f"unknown course ID or self-match for {query.query_id}")
    return tuple(courses[course_id] for course_id in candidates)


def _course_scope(course):
    return _key(course.institution), course.catalog_year[:4]


def _validate_scope(query, candidates):
    if not (query.target.program.strip() and _valid_catalog_year(query.target.catalog_year)):
        raise ValueError(f"incomplete target scope for {query.query_id}")
    target = _key(query.target.institution), query.target.catalog_year[:4]
    if any(_course_scope(course) != target for course in candidates):
        raise ValueError(f"candidate is outside target institution or catalog_year for {query.query_id}")


def _validate_cutoff(query, members, artifacts):
    refs = {query.evidence_artifact_id, *(course.artifact_id for course in members)}
    cutoff = _observation_date(query.cutoff)
    if cutoff is None or not refs <= artifacts.keys():
        raise ValueError(f"missing cutoff or artifact reference for {query.query_id}")
    if any(artifacts[ref].available_on > query.cutoff for ref in refs):
        raise ValueError(f"artifact unavailable by query cutoff for {query.query_id}")


def _validate_query(query, courses, artifacts):
    if query.split not in {"dev", "holdout"}:
        raise ValueError(f"invalid split for {query.query_id}")
    candidates = _pool(query, courses)
    _validate_label(query)
    _validate_scope(query, candidates)
    members = (courses[query.course_id], *candidates)
    _validate_cutoff(query, members, artifacts)
    return members


def _split_keys(courses):
    return {
        "course ID": {_key(course.course_id) for course in courses},
        "institution": {_key(course.institution) for course in courses},
        "catalog_year": {course.catalog_year[:4] for course in courses},
        "family": {_key(course.family) for course in courses},
        "model text": {" ".join(_tokens(_blind_text(course))) for course in courses},
    }


def _validate_split(dev, holdout):
    left, right = _split_keys(dev), _split_keys(holdout)
    overlaps = [f"{name} ({len(values & right[name])})" for name, values in left.items() if values & right[name]]
    if overlaps:
        raise ValueError(f"split leakage across {', '.join(overlaps)}")


def _frozen_digest(benchmark, artifacts, courses, queries):
    payload = {
        "protocol": "course-ranking-v1",
        "data_kind": benchmark.data_kind,
        "artifacts": [asdict(artifacts[key]) for key in sorted(artifacts)],
        "courses": [asdict(courses[key]) for key in sorted(courses)],
        "queries": [asdict(queries[key]) for key in sorted(queries)],
    }
    return sha256(json.dumps(payload, ensure_ascii=False, separators=(",", ":"), sort_keys=True).encode()).hexdigest()


def preflight(benchmark: Benchmark) -> Audit:
    """Require a rights-cleared, dated and disjoint benchmark before ranking."""
    if benchmark.data_kind not in {"public-reviewed", "fictional-test-only"}:
        raise ValueError("expected a declared public-reviewed or fictional-test-only data kind")
    artifacts = _unique_index(benchmark.artifacts, "artifact_id")
    courses = _unique_index(benchmark.courses, "course_id")
    queries = _unique_index(benchmark.queries, "query_id")
    for artifact in artifacts.values():
        _validate_artifact(artifact)
    for course in courses.values():
        _validate_course(course, artifacts)
    members, splits = defaultdict(set), defaultdict(list)
    for query in queries.values():
        members[query.split].update(_validate_query(query, courses, artifacts))
        splits[query.split].append(query)
    _validate_split(members["dev"], members["holdout"])
    return _audit(benchmark, artifacts, courses, queries, splits)


def _audit(benchmark, artifacts, courses, queries, splits):
    dev, holdout = splits["dev"], splits["holdout"]
    if not any(query.equivalent_ids for query in dev):
        raise ValueError("at least one reviewed-positive development query is required")
    families = {_key(courses[query.course_id].family) for query in holdout if query.equivalent_ids}
    if len(families) < 2:
        raise ValueError("at least two positive holdout families are required")
    digest = _frozen_digest(benchmark, artifacts, courses, queries)
    return Audit(digest, len(dev), len(holdout), len(families), sum(not query.equivalent_ids for query in holdout))


def _lexical(clauses, query):
    return _bm25(clauses, sorted(set(_tokens(query))))


def make_retriever(kind: str, embedder: Embedder | None = None) -> Ranker:
    """Adapt the local BM25, embedding or reciprocal-rank fusion implementation."""
    if kind not in {"bm25", "embedding", "hybrid"}:
        raise ValueError(f"unknown course retrieval method: {kind}")
    if kind != "bm25" and embedder is None:
        raise ValueError("embedding and hybrid course retrieval require a local embedding adapter")

    def rank(query, candidates):
        scope = RetrievalScope("", "", "")
        provenance = Provenance("", "", "", None, "")
        clauses = [Clause(f"{index:09d}", scope, text, provenance) for index, text in enumerate(candidates)]
        if not clauses:
            return Ranking(())
        hits = _retrieval_hits(kind, clauses, query, embedder)
        return Ranking(tuple(int(hit.clause.clause_id) for hit in hits))

    return rank


def _retrieval_hits(kind, clauses, query, embedder):
    if kind == "bm25":
        return _lexical(clauses, query)
    dense = _dense(clauses, query, embedder)
    return _fuse(_lexical(clauses, query), dense) if kind == "hybrid" else dense


bm25 = make_retriever("bm25")


def _validate_ranking(ranking, count):
    if ranking.no_equivalent is not None and type(ranking.no_equivalent) is not bool:
        raise ValueError("optional no-equivalent decision must be boolean")
    if any(type(index) is not int or not 0 <= index < count for index in ranking.indices):
        raise ValueError("candidate indices must be integers in the pool")
    if len(set(ranking.indices)) != len(ranking.indices):
        raise ValueError("candidate indices must be unique")


def rerank(first: Ranker, score_pairs: PairScorer, *, depth: int) -> Ranker:
    """Rescore the first-stage prefix with a local query-candidate scorer."""
    if depth < 1:
        raise ValueError("reranker depth must be positive")

    def rank(query, candidates):
        initial = first(query, candidates)
        _validate_ranking(initial, len(candidates))
        head = initial.indices[:depth]
        if not head:
            return Ranking(())
        scores = tuple(score_pairs(query, [candidates[index] for index in head]))
        if len(scores) != len(head) or not all(math.isfinite(score) for score in scores):
            raise ValueError("reranker must return one finite score per candidate")
        reordered = tuple(index for _, index in sorted(zip(scores, head), key=lambda pair: -pair[0]))
        return Ranking(reordered + initial.indices[depth:])

    return rank


def _case_inputs(query, courses):
    # The permutation depends only on the query ID and candidate IDs, independent of the labels.
    def order(course_id):
        return sha256(json.dumps([query.query_id, course_id]).encode()).digest()

    candidate_ids = sorted(query.candidate_ids, key=order)
    text = _model_text(courses[query.course_id])
    candidates = tuple(_model_text(courses[course_id]) for course_id in candidate_ids)
    return text, candidates, candidate_ids


def _measure(method, text, candidates):
    start = perf_counter_ns()
    ranking = method.rank(text, candidates)
    latency = (perf_counter_ns() - start) / 1e6
    _validate_ranking(ranking, len(candidates))
    return ranking, latency


def _quality(indices, relevant):
    first = next((rank for rank, index in enumerate(indices, 1) if index in relevant), None)
    return float(first == 1), 1 / first if first else 0.0, len(relevant.intersection(indices[:5])) / len(relevant)


def _open_set(rows):
    positives = [decision for positive, decision in rows if positive]
    negatives = [decision for positive, decision in rows if not positive]
    report = {
        "positive_labels": len(positives), "explicit_no_equivalent_labels": len(negatives),
        "decision_count": sum(decision is not None for _, decision in rows),
        "status": "no_explicit_labels", "no_equivalent_recall": None, "positive_acceptance": None,
    }
    if negatives:
        report["status"] = "missing_decisions"
        if report["decision_count"] == len(rows):
            report.update(status="measured", no_equivalent_recall=negatives.count(True) / len(negatives),
                          positive_acceptance=positives.count(False) / len(positives))
    return report


def _run(method, holdout, courses):
    values, latencies, decisions = [], [], []
    for query in holdout:
        text, candidates, ids = _case_inputs(query, courses)
        ranking, latency = _measure(method, text, candidates)
        latencies.append(latency)
        relevant = {index for index, course_id in enumerate(ids) if course_id in query.equivalent_ids}
        decisions.append((bool(relevant), ranking.no_equivalent))
        if relevant:
            values.append(_quality(ranking.indices, relevant))
    latencies.sort()
    row = {
        "pin": method.pin,
        "latency_ms": {"p50": _percentile(latencies, .5), "p95": _percentile(latencies, .95)},
        "open_set": _open_set(decisions),
    }
    return row, values


def _bootstrap_columns(columns, families, draws):
    groups = defaultdict(list)
    for index, family in enumerate(families):
        groups[family].append(index)
    group_indices = [groups[family] for family in sorted(groups)]
    rng = random.Random(0)
    samples = [[] for _ in columns]
    for _ in range(draws):
        indices = [index for group in rng.choices(group_indices, k=len(groups)) for index in group]
        for values, sample in zip(columns, samples):
            sample.append(fmean(values[index] for index in indices))
    return list(map(sorted, samples))


def _metric_report(rows, families, draws):
    columns = list(zip(*rows, strict=True))
    samples = _bootstrap_columns(columns, families, draws)
    return {
        key: {"value": fmean(values), "denominator": len(values),
              "interval_95": (_percentile(sample, .025), _percentile(sample, .975))}
        for key, values, sample in zip(_METRICS, columns, samples)
    }


def _deltas(current, baseline):
    return [tuple(left - right for left, right in zip(candidate, reference))
            for candidate, reference in zip(current, baseline, strict=True)]


def _validate_digest(benchmark, expected_digest, audit):
    if expected_digest is None and benchmark.data_kind == "public-reviewed":
        raise ValueError("public runs require a previously frozen digest")
    if expected_digest is not None and expected_digest != audit.digest:
        raise ValueError("benchmark does not match the frozen digest")


def _validate_methods(methods, draws):
    if type(draws) is not int or not 1 <= draws <= 100_000 or not methods:
        raise ValueError("evaluation needs one or more methods and 1 to 100,000 bootstrap draws")
    if len({method.name for method in methods}) != len(methods):
        raise ValueError("method names must be unique")
    if any(not method.name.strip() or not method.pin.strip() for method in methods):
        raise ValueError("methods need nonblank names and pins")


def evaluate(benchmark: Benchmark, methods: Sequence[Method], *, expected_digest: str | None = None,
             draws: int = 10_000) -> dict:
    """Measure every method on the same frozen, label-blind holdout."""
    audit = preflight(benchmark)
    _validate_digest(benchmark, expected_digest, audit)
    _validate_methods(methods, draws)
    courses = {course.course_id: course for course in benchmark.courses}
    holdout = sorted((query for query in benchmark.queries if query.split == "holdout"), key=lambda row: row.query_id)
    families = [_key(courses[query.course_id].family) for query in holdout if query.equivalent_ids]
    measured = {method.name: _run(method, holdout, courses) for method in methods}
    reports = {}
    for name, (row, quality) in measured.items():
        row["ranking"] = _metric_report(quality, families, draws)
        if name != "bm25" and "bm25" in measured:
            row["delta_vs_bm25"] = _metric_report(_deltas(quality, measured["bm25"][1]), families, draws)
        reports[name] = row
    return {"data_kind": benchmark.data_kind, "frozen_digest": audit.digest, "holdout_queries": len(holdout),
            "positive_holdout_families": audit.positive_family_count, "bootstrap_draws": draws, "methods": reports}
