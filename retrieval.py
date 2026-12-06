"""Score the same public clause corpus with and without explicit authority scope."""

from collections import Counter
import json
import math
from pathlib import Path
import re

from evidence import ANY, decide, matches

from versions import CLAS_TERM_SOURCES, IRSC_ROLLOUT, ROUTE_GUARANTEE, ROUTE_SNAPSHOTS, SOURCES, directconnect_scope

# Each rule is keyed by named pathway/program, target term, and student question.
# Historical and explanatory documents are deliberately not operative rules.
RULE_SCOPES = {
    **{source: ("uf-clas-cs", term, "program", None) for term, source in CLAS_TERM_SOURCES.items()},
    ROUTE_GUARANTEE: ("directconnect", "dec-2026", "limited-access", None),
}

# Compatibility view of the legacy context table.
CONTEXT = {
    ("directconnect", "fall-2025"): IRSC_ROLLOUT,
    ("directconnect", "dec-2026"): {origin: sources[:1] for origin, sources in ROUTE_SNAPSHOTS.items()},
}


def tokenize(value):
    return re.findall(r"[a-z0-9]+", value.casefold())


def lexical_rank(query):
    """Unfielded BM25 over exactly the public snippets the scoped method can see."""
    docs = {key: tokenize(" ".join((key, source["section"], source["summary"])))
            for key, source in SOURCES.items()}
    lengths = sum(map(len, docs.values())) / len(docs)
    terms = set(tokenize(query))
    df = Counter(term for words in docs.values() for term in set(words))
    scores = {}
    for key, words in docs.items():
        frequencies = Counter(words)
        score = 0
        for term in sorted(terms & frequencies.keys()):
            freq = frequencies[term]
            idf = math.log(1 + (len(docs) - df[term] + 0.5) / (df[term] + 0.5))
            score += idf * freq * 2.2 / (freq + 1.2 * (0.25 + 0.75 * len(words) / lengths))
        if score > 0:
            scores[key] = score
    return sorted(scores, key=lambda key: (-scores[key], key))


def scoped(question):
    lane, term, stage = (question[field] for field in ("lane", "term", "stage"))
    origin = question.get("origin")
    applicable = [source for source, (*key, campus) in RULE_SCOPES.items()
                  if matches((*key, ANY if campus is None else campus), (lane, term, stage, origin))]
    kind, evidence = directconnect_scope(term, origin) if lane == "directconnect" else ("unknown", ())
    context = decide((
        (("snapshot", ANY), evidence[:1]),
        (("rollout-context", ANY), evidence),
        ((ANY, True), (ROUTE_GUARANTEE,)),
        ((ANY, False), ()),
    ), kind, ROUTE_GUARANTEE in applicable)
    if ROUTE_GUARANTEE in context:
        applicable.remove(ROUTE_GUARANTEE)
    explanation = decide((
        ((True, "limited-access", ANY), "UCF's published institutional route does not answer admission to a limited-access program."),
        ((True, ANY, ANY), "Program and target term match the published prerequisite clause. This is not an admission decision."),
        ((False, ANY, "caveat"), "Origin is missing or outside this retrieval slice's supported origin scope. UCF's published limited-access caveat is context only. No controlling clause applied; institutional route eligibility and program admission are not determined."),
        ((False, ANY, "rollout"), "The board decision and launch give rollout context, not a verified operative cutoff. No controlling clause applied."),
        ((False, ANY, "none"), "No rule matches the requested program, stage and term in this retrieval slice. Do not borrow another program's rule."),
    ), bool(applicable), stage, _context_kind(context))
    return {"applicable": applicable, "context_only": list(context), "explanation": explanation}


def _context_kind(context):
    if ROUTE_GUARANTEE in context:
        return "caveat"
    return "rollout" if context else "none"


def demo():
    from score_typed import compare_citations

    folder = Path(__file__).parent / "policy"
    cases = json.loads((folder / "florida-retrieval-boundaries.json").read_text())
    labels = json.loads((folder / "florida-retrieval-labels.json").read_text())
    scores = {method: {"exact": 0, "nonauthoritative_promotions": 0, "failed_abstentions": 0}
              for method in ("scoped", "bm25")}
    for question in cases:
        expected = set(labels[question["id"]])
        match = scoped(question)
        rank = lexical_rank(question["query"])
        question.update({"scoped": match, "bm25_top1": rank[:1], "expected": sorted(expected)})
        for name, hits in (("scoped", match["applicable"]), ("bm25", rank[:1])):
            state = scores[name]
            citations = compare_citations(hits, expected)
            state["exact"] += citations.exact
            state["nonauthoritative_promotions"] += len(citations.extra)
            state["failed_abstentions"] += not expected and bool(hits)
    used = {source for question in cases for source in
            (*question["scoped"]["applicable"], *question["scoped"]["context_only"], *question["bm25_top1"])}
    return {"cases": cases, "scores": scores, "sources": {key: SOURCES[key] for key in sorted(used)},
            "scope": "Each method can read the same seven public summaries. Scope fields are supplied explicitly, not automatically inferred from text."}
