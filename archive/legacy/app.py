"""Command-line interface for the synthetic transfer pathway audit."""

import argparse
from datetime import date
import json

from audit import EvidenceGraph, audit
from fixtures import CAMPUS, CASES, COLLEGE, EDGES, ORIGIN, QUESTIONS
from historical import historical_demo
from florida import PROGRAMS as FL_PROGRAMS, SNAPSHOT as FL_SNAPSHOT, custom_audit
from florida import demo as florida_demo
import retrieval
import versions


NOTICE = (
    "Synthetic fixtures do not represent actual institutional policy. "
    "Results cover one certification route for breadth only."
)


def compare(graph):
    questions = {}
    exact_matches = {"graph": 0, "keyword": 0}
    for text, (question, expected) in QUESTIONS.items():
        # Both methods get the same scope and predicate. Keyword matches those
        # terms as unordered words in edge text, without interval semantics.
        terms = {term.casefold() for term in (*question.subject, question.predicate)}
        keyword_hits = [
            edge.id for edge in graph.edges
            if terms <= set(" ".join((*edge.subject, edge.predicate, edge.object)).casefold().split())
        ]
        graph_hits = [edge.id for edge in graph.retrieve(question)]
        questions[text] = {"expected": expected, "graph": graph_hits, "keyword": keyword_hits}
        exact_matches["graph"] += set(graph_hits) == set(expected)
        exact_matches["keyword"] += set(keyword_hits) == set(expected)
    return {"questions": questions, "exact_matches": exact_matches}


def parse_date(value):
    try:
        parsed = date.fromisoformat(value)
    except ValueError:
        raise argparse.ArgumentTypeError("invalid date, expected YYYY-MM-DD") from None
    if parsed.isoformat() != value:
        raise argparse.ArgumentTypeError("invalid date, expected YYYY-MM-DD")
    return parsed


def _version_payload(inputs):
    output = versions.audit(inputs)
    ids = {source_id for key in ("route", "screen") for source_id in output[key]["sources"]}
    return {"inputs": inputs, **output, "evidence": {key: versions.SOURCES[key] for key in ids}}


def _clas(term, physics_ii, other_prereqs):
    return _version_payload(versions.clas(term, physics_ii, other_prereqs))


def _directconnect(term, origin, credential):
    return _version_payload(versions.ucf(term, origin, credential))


def _custom(program, aa, course, as_of, on_error):
    awarded = {"yes": True, "no": False, "unknown": None}[aa]
    try:
        return custom_audit(program, awarded, course, as_of.isoformat())
    except ValueError as exc:
        on_error(str(exc))


def _demo():
    graph = EvidenceGraph(EDGES)
    return {"notice": NOTICE, "audits": {name: audit(graph, *case) for name, case in CASES.items()}}


def _compare():
    return {"notice": NOTICE, **compare(EvidenceGraph(EDGES))}


def _audit(date, origin, campus, college, certification, continuity):
    return {"notice": NOTICE, **audit(EvidenceGraph(EDGES), date, origin, campus, college, certification, continuity)}


def main(argv=None):
    parser = argparse.ArgumentParser(description=NOTICE)
    commands = parser.add_subparsers(dest="command", required=True)
    routes = {}

    def route(name, handler, *, help):
        routes[name] = handler
        return commands.add_parser(name, help=help)

    route("demo", _demo, help="run all labeled synthetic audit cases")
    route("compare", _compare, help="compare retrieval with fixed evidence labels")
    route("florida", florida_demo, help="compare hypothetical Santa Fe to UF cases against cited Florida policy")
    florida_custom = route(
        "florida-audit", _custom, help="check custom hypothetical evidence against the Santa Fe to UF snapshot",
    )
    florida_custom.set_defaults(on_error=florida_custom.error)
    florida_custom.add_argument("--program", choices=sorted(FL_PROGRAMS), required=True)
    florida_custom.add_argument("--aa", choices=("yes", "no", "unknown"), default="unknown")
    florida_custom.add_argument("--as-of", type=parse_date, default=date.fromisoformat(FL_SNAPSHOT))
    florida_custom.add_argument("--course", metavar="CODE=GRADE", action="append", default=[],
                                help="repeat as needed; use a letter grade, not-completed, or unknown")
    route("florida-retrieval", retrieval.demo, help="audit boundary cases with scoped retrieval versus BM25")
    route("florida-versions", versions.demo, help="compare version-qualified and latest-only policy checks")
    clas = route("florida-clas-cs", _clas, help="audit UF CLAS CS Physics II staging")
    clas.add_argument("--term", choices=versions.CLAS_TERMS, required=True)
    clas.add_argument("--physics-ii", choices=("complete", "missing", "unknown"), default="unknown")
    clas.add_argument("--other-prereqs", choices=("complete", "missing", "unknown"), default="unknown")
    pair = route("florida-clas-pair", versions.pair, help="compare Fall 2026 and Spring 2027 UF CLAS CS with identical fictitious facts")
    pair.add_argument("--equivalence", choices=tuple(versions.EQUIVALENCE), default="unknown",
                      help="synthetic fixture only; real equivalence evidence is not available")
    directconnect = route("florida-directconnect", _directconnect, help="audit the scoped UCF institution route")
    directconnect.add_argument("--term", choices=versions.ROUTE_TERMS, required=True)
    directconnect.add_argument("--origin", choices=("irsc", "valencia"), required=True)
    directconnect.add_argument("--credential", choices=("aa", "as-articulated", "as-other", "none", "unknown"), default="unknown")
    route("historical", historical_demo, help="evaluate a synthetic course under official Cal-GETC §10.2(1)")
    single = route("audit", _audit, help="audit one case against the synthetic graph")
    single.add_argument("--date", type=parse_date, required=True)
    single.add_argument("--origin", default=ORIGIN)
    single.add_argument("--campus", default=CAMPUS)
    single.add_argument("--college", default=COLLEGE)
    single.add_argument("--certification", choices=("legacy", "calgetc", "none"), required=True)
    single.add_argument("--continuity", choices=("yes", "no", "unknown"), default="unknown")
    options = vars(parser.parse_args(argv))
    handler = routes[options.pop("command")]
    print(json.dumps(handler(**options), indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
