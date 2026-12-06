"""Export public source paraphrases and development metrics for the offline showcase."""

import argparse
import json
from pathlib import Path
from urllib.parse import urlsplit


ROOT = Path(__file__).resolve().parents[2]
CORPUS = Path(__file__).resolve().parent / "qa"
REPORTS = ROOT / "docs" / "copilot"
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


def development_results():
    retrieval = json.loads((REPORTS / "qa-retrieval-dev.json").read_text(encoding="utf-8"))
    generation = json.loads((REPORTS / "qa-generation-dev.json").read_text(encoding="utf-8"))
    if generation["run"]["split"] != "development":
        raise ValueError("The showcase requires development generation results")
    generation_fields = (
        "n", "reference_disposition_matches", "wilson95_disposition",
        "seconds_p50", "seconds_p95_nearest_rank",
    )
    return {
        "retrieval": {key: retrieval[key] for key in ("model", "case_count", "passages", "metrics")},
        "generation": {
            "model": generation["run"]["model"],
            "case_count": generation["run"]["case_count"],
            "methods": {
                name: {key: result[key] for key in generation_fields}
                for name, result in generation["methods"].items()
            },
        },
    }


def heldout_retrieval():
    report = json.loads((REPORTS / "qa-retrieval-holdout.json").read_text(encoding="utf-8"))
    if report["split"] != "source_family.holdout":
        raise ValueError("The release requires the primary held-out retrieval cohort")
    return {key: report[key] for key in ("case_count", "bootstrap", "hit_at_1", "hit_at_5")}


def heldout_generation():
    report = json.loads((REPORTS / "qa-baseline-holdout.json").read_text(encoding="utf-8"))
    run = report["run"]
    if run["split"] != "source_family.holdout" or run["case_count"] != report["paired_disposition_matches"]["n"]:
        raise ValueError("The release requires aligned held-out baseline results")
    fields = ("disposition_match", "abstention_rate")
    return {
        "model": run["model"],
        "case_count": run["case_count"],
        "methods": {
            name: {
                **{metric: report["metrics"][metric][name] for metric in fields},
                "latency": result["latency_seconds"],
            }
            for name, result in report["methods"].items()
        },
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
        "development": development_results(),
        "holdout_retrieval": heldout_retrieval(),
        "holdout_generation": heldout_generation(),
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
