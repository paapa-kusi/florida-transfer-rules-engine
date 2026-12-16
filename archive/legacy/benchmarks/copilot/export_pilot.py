"""Export public source paraphrases and verifier results for the offline showcase."""

import argparse
from datetime import date
from itertools import product
import json
from pathlib import Path
from urllib.parse import urlsplit
import sys


ROOT = Path(__file__).resolve().parents[2]
CORPUS = Path(__file__).resolve().parent / "qa"
DESTINATION = ROOT / "showcase" / "copilot" / "data.js"

# Preview questions come from the primary development partition. The mapped
# passages are publisher paraphrases from the public index, not answer labels.
PREVIEWS = {
    "uf-faq:transferable-courses": "uf01-01",
    "ucf-credit:degree-use": "ucf03-01",
    "fsu-faq:degree-use": "fsu01-05",
    "usf-faq:degreeworks-review": "usf01-03",
    "uf-faq:quarter-hours": "uf01-02",
    "ucf-credit:syllabus-review": "ucf03-02",
    "fsu-faq:term-offers": "fsu01-04",
    "usf-faq:grades-in-progress": "usf01-02",
}


def rows(name):
    path = CORPUS / f"{name}.jsonl"
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def public_source(source):
    if source["access"] != "public first-party publisher" or source["reuse"] != "citation and factual paraphrase only":
        raise ValueError(f"Source is outside the showcase policy: {source['id']}")
    return {
        key: source[key]
        for key in ("institution", "publisher", "title", "version")
    }


def public_passage(row, source):
    if row["institution"] != source["institution"] or row["observed_on"] != source["observed_on"]:
        raise ValueError(f"Source metadata disagrees with passage: {row['id']}")
    if row["url"] != source["url"] or urlsplit(row["url"]).scheme != "https":
        raise ValueError(f"Passage lacks its registered HTTPS citation: {row['id']}")
    return {
        key: row[key] for key in ("source_id", "locator", "observed_on", "target_term", "text", "url")
    }


def add_previews(passages, questions, splits):
    allowed = set(splits["source_family"]["development"])
    allowed -= set(splits["year"]["holdout"]) | set(splits["year"]["embargoed"])
    for passage_id, question_id in PREVIEWS.items():
        question = questions[question_id]
        passage = passages[passage_id]
        if question_id not in allowed or question["question_source_id"] != passage["source_id"]:
            raise ValueError(f"Preview is outside its public development source: {question_id}")
        if question["lineage"] not in {"published_faq_paraphrase", "official_policy_derived"}:
            raise ValueError(f"Preview is outside the source-question pilot: {question_id}")
        passage["question"] = question["question"]
        passage["faq"] = question["lineage"] == "published_faq_paraphrase"


def uf_physics_check():
    # This build-time import keeps the public page free of runtime model/API calls.
    sys.path.insert(0, str(ROOT))
    from copilot.verification import verify_policy
    from typed_policy import AsOf, CourseStatus, FactRecord, Modality, Question, Scope, Term, TermKind, default_registry

    registry = default_registry()
    observed = date(2026, 12, 6)
    facts = dict(case_id="public-physics-ii-check", scope=Scope.RESTRICTED_MAJOR, subject="uf-clas-cs",
                 modality=Modality.RESIDENTIAL, question=Question.SELECTED_PHYSICS_II_LAB,
                 term_kind=TermKind.APPLICATION, target_term=Term(2027, "SPRING"),
                 question_as_of=AsOf.TARGET_TERM, evaluation_date=observed, observation_date=observed)
    choices = CourseStatus.COMPLETE, CourseStatus.MISSING, CourseStatus.UNKNOWN
    return [physics_result(verify_policy, FactRecord(**facts, physics_ii_lecture=lecture,
                                                     physics_ii_lab=lab), registry)
            for lecture, lab in product(choices, repeat=2)]


def physics_result(verify, fact, registry):
    answer = verify(fact, registry)
    return {
        "lecture": fact.physics_ii_lecture.name,
        "lab": fact.physics_ii_lab.name,
        "decision": answer["decision"],
        "reason": answer["reason"],
        "citations": answer["citations"],
    }


def bundle():
    sources = {row["id"]: row for row in rows("sources")}
    passages = {
        row["id"]: public_passage(row, sources[row["source_id"]]) for row in rows("evidence")
    }
    questions = {row["id"]: row for row in rows("questions")}
    splits = json.loads((CORPUS / "split_manifest.json").read_text(encoding="utf-8"))
    add_previews(passages, questions, splits)
    ordered = [*PREVIEWS, *(passage_id for passage_id in passages if passage_id not in PREVIEWS)]
    return {
        "sources": {key: public_source(row) for key, row in sources.items()},
        "passages": [passages[passage_id] for passage_id in ordered],
        "physics_check": uf_physics_check(),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Check that the checked-in browser bundle is current.")
    args = parser.parse_args()
    data = json.dumps(bundle(), ensure_ascii=True, separators=(",", ":"))
    script = f"// Generated by benchmarks/copilot/export_pilot.py.\nglobalThis.transferPilot = {data};\n"
    if not args.check:
        DESTINATION.write_text(script, encoding="utf-8")
    elif not DESTINATION.is_file() or DESTINATION.read_text(encoding="utf-8") != script:
        parser.exit(1, "Pilot data needs regeneration. Run python3 -B benchmarks/copilot/export_pilot.py.\n")


if __name__ == "__main__":
    main()
