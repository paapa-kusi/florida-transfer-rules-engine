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


def main(argv=None):
    parser = argparse.ArgumentParser(description=NOTICE)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("demo", help="run all labeled synthetic audit cases")
    commands.add_parser("compare", help="compare retrieval with fixed evidence labels")
    commands.add_parser("florida", help="compare hypothetical Santa Fe to UF cases against cited Florida policy")
    florida_custom = commands.add_parser(
        "florida-audit", help="check custom hypothetical evidence against the Santa Fe to UF snapshot",
    )
    florida_custom.add_argument("--program", choices=sorted(FL_PROGRAMS), required=True)
    florida_custom.add_argument("--aa", choices=("yes", "no", "unknown"), default="unknown")
    florida_custom.add_argument("--as-of", type=parse_date, default=date.fromisoformat(FL_SNAPSHOT))
    florida_custom.add_argument("--course", metavar="CODE=GRADE", action="append", default=[],
                                help="repeat as needed; use a letter grade, not-completed, or unknown")
    commands.add_parser("florida-retrieval", help="audit boundary cases with scoped retrieval versus BM25")
    commands.add_parser("florida-versions", help="compare version-qualified and latest-only policy checks")
    clas = commands.add_parser("florida-clas-cs", help="audit UF CLAS CS Physics II staging")
    clas.add_argument("--term", choices=versions.CLAS_TERMS, required=True)
    clas.add_argument("--physics-ii", choices=("complete", "missing", "unknown"), default="unknown")
    clas.add_argument("--other-prereqs", choices=("complete", "missing", "unknown"), default="unknown")
    pair = commands.add_parser("florida-clas-pair", help="compare Fall 2026 and Spring 2027 UF CLAS CS with identical fictitious facts")
    pair.add_argument("--equivalence", choices=tuple(versions.EQUIVALENCE), default="unknown",
                      help="synthetic fixture only; real equivalence evidence is not available")
    route = commands.add_parser("florida-directconnect", help="audit the scoped UCF institution route")
    route.add_argument("--term", choices=versions.ROUTE_TERMS, required=True)
    route.add_argument("--origin", choices=("irsc", "valencia"), required=True)
    route.add_argument("--credential", choices=("aa", "as-articulated", "as-other", "none", "unknown"), default="unknown")
    commands.add_parser("historical", help="evaluate a synthetic course under official Cal-GETC §10.2(1)")
    single = commands.add_parser("audit", help="audit one case against the synthetic graph")
    single.add_argument("--date", type=parse_date, required=True)
    single.add_argument("--origin", default=ORIGIN)
    single.add_argument("--campus", default=CAMPUS)
    single.add_argument("--college", default=COLLEGE)
    single.add_argument("--certification", choices=("legacy", "calgetc", "none"), required=True)
    single.add_argument("--continuity", choices=("yes", "no", "unknown"), default="unknown")
    args = parser.parse_args(argv)

    if args.command == "florida-retrieval":
        print(json.dumps(retrieval.demo(), indent=2, sort_keys=True))
        return 0
    if args.command == "florida-clas-pair":
        print(json.dumps(versions.pair(args.equivalence), indent=2, sort_keys=True))
        return 0
    if args.command in {"florida-versions", "florida-clas-cs", "florida-directconnect"}:
        if args.command == "florida-versions":
            payload = versions.demo()
        else:
            inputs = (versions.clas(args.term, args.physics_ii, args.other_prereqs)
                      if args.command == "florida-clas-cs"
                      else versions.ucf(args.term, args.origin, args.credential))
            output = versions.audit(inputs)
            ids = {source_id for key in ("route", "screen") for source_id in output[key]["sources"]}
            payload = {"inputs": inputs, **output, "evidence": {key: versions.SOURCES[key] for key in ids}}
        print(json.dumps(payload, indent=2, sort_keys=True))
        return 0
    if args.command == "florida-audit":
        awarded = {"yes": True, "no": False, "unknown": None}[args.aa]
        try:
            result = custom_audit(args.program, awarded, args.course, args.as_of.isoformat())
        except ValueError as exc:
            florida_custom.error(str(exc))
        print(json.dumps(result, indent=2, sort_keys=True))
        return 0
    if args.command == "florida":
        print(json.dumps(florida_demo(), indent=2, sort_keys=True))
        return 0
    if args.command == "historical":
        print(json.dumps(historical_demo(), indent=2, sort_keys=True))
        return 0

    graph = EvidenceGraph(EDGES)
    if args.command == "demo":
        result = {"audits": {name: audit(graph, *case) for name, case in CASES.items()}}
    elif args.command == "compare":
        result = compare(graph)
    else:
        result = audit(graph, args.date, args.origin, args.campus, args.college,
                       args.certification, args.continuity)
    print(json.dumps({"notice": NOTICE, **result}, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
