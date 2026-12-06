"""Extract limited prerequisite proposals from pinned institutional PDF pages."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
from time import perf_counter

CATALOGS = (
    ("UF", "2025-2026", "337839634a134a31789649da6183755b10c58dd4850031aa7025b4fd2ef44e06",
     [1944, 2059, 2060, 2372, 2373, 2374]),
    ("FSU", "2024-2025", "7073d0e887d98579e8c40d332fc24f98ba52e4e3bf4c471c0a95f0b1af078057", [240, 241]),
)
PDFKIT = """
import Foundation
import PDFKit

let path = CommandLine.arguments[1]
let document = PDFDocument(url: URL(fileURLWithPath: path))!
var pages: [String: String] = [:]
for argument in CommandLine.arguments.dropFirst(2) {
    let page = Int(argument)!
    pages[argument] = document.page(at: page - 1)!.string!
}
let output = try JSONEncoder().encode(pages)
FileHandle.standardOutput.write(output)
"""
CODE = r"[A-Z]{3}[ \t]+[0-9]{4}[A-Z]?"
CODE_TOKEN = re.compile(rf"(?<!\w){CODE}(?!\w)")
HEADINGS = {
    "UF": re.compile(rf"^(?P<code>{CODE})[ \t]+[^\n]*\bCredits?[ \t]*$", re.MULTILINE),
    "FSU": re.compile(rf"^(?P<code>{CODE})\.[ \t]+[^\n]+", re.MULTILINE),
}
PREREQUISITE = re.compile(r"\bPrerequisites?:\s*([^.;]+)", re.IGNORECASE)
COREQUISITE = re.compile(r"\bCorequisites?:\s*", re.IGNORECASE)
GRADE = re.compile(r"\s+with\s+(?:a\s+)?(?:minimum\s+)?grade(?P<plural>s?)\s+of\s+(?P<grade>[ABCDF][+-]?)(?:\s+or\s+better)?\s*$", re.IGNORECASE)
CONNECTOR = re.compile(r"\s+(and|or)\s+", re.IGNORECASE)
PUNCTUATION = str.maketrans({"“": "", "”": "", "–": "-", "−": "-"})

def canonical_code(value):
    return " ".join(value.split())

def interpret_groups(clause):
    clause = " ".join(clause.translate(PUNCTUATION).split()).strip()
    floor = GRADE.search(clause)
    if floor:
        clause = clause[:floor.start()]
    tokens = CONNECTOR.split(clause)
    courses = tokens[::2]
    connectors = {connector.lower() for connector in tokens[1::2]}
    if len(connectors) > 1 or not all(CODE_TOKEN.fullmatch(course) for course in courses):
        return None, "outside_course_group_grammar"
    if floor and connectors == {"and"} and not floor["plural"]:
        return None, "ambiguous_group_grade"
    grade = floor["grade"].upper() if floor else None
    return assemble_groups(courses, connectors, grade), None

def assemble_groups(courses, connectors, grade):
    alternatives = [canonical_code(course) for course in courses]
    if connectors == {"or"}:
        return [{"any_of": alternatives, "minimum_grade": grade}]
    return [{"any_of": [code], "minimum_grade": grade} for code in alternatives]

def propose_record(code, page, entry):
    flags = []
    if COREQUISITE.search(entry):
        flags.append("corequisite_unparsed")
    clause = PREREQUISITE.search(entry)
    if not clause:
        return {"code": code, "page": page, "status": "no_labeled_clause",
                "groups": None, "directed_edge_candidates": [], "flags": flags}
    edges = sorted({canonical_code(match.group()) for match in CODE_TOKEN.finditer(clause[1])})
    groups, reason = interpret_groups(clause[1])
    if reason:
        flags.append(reason)
    return {"code": code, "page": page, "status": "parsed" if groups is not None else "unsupported",
            "groups": groups, "directed_edge_candidates": edges, "flags": flags}

def extract_page(institution, page, content):
    headings = list(HEADINGS[institution].finditer(content))
    endings = [heading.start() for heading in headings[1:]] + [len(content)]
    return [
        propose_record(canonical_code(heading["code"]), page, content[heading.start():end])
        for heading, end in zip(headings, endings)
    ]

def extract_catalog(pdf_dir, institution, edition, expected_digest, page_numbers):
    path = pdf_dir / f"{institution}-{edition}.pdf"
    digest = sha256(path.read_bytes()).hexdigest()
    if digest != expected_digest:
        raise ValueError(f"Catalog digest changed for {institution} {edition}")
    process = subprocess.run(
        ["swift", "-e", PDFKIT, str(path), *map(str, page_numbers)],
        check=True, capture_output=True, text=True,
    )
    pages = json.loads(process.stdout)
    courses = []
    for page in page_numbers:
        courses.extend(extract_page(institution, page, pages[str(page)]))
    return {
        "institution": institution, "catalog_year": edition, "pdf_sha256": digest,
        "pages_attempted": page_numbers, "courses": courses,
        "scope_mode": "course_entry_only_department_and_program_rules_unparsed",
    }

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pdf-dir", type=Path, default=Path("build/copilot/raw-catalogs"))
    args = parser.parse_args()
    start = perf_counter()
    catalogs = [extract_catalog(args.pdf_dir, *catalog) for catalog in CATALOGS]
    print(json.dumps({
        "catalogs": catalogs,
        "implementation_sha256": sha256(Path(__file__).read_bytes()).hexdigest(),
        "elapsed_seconds": round(perf_counter() - start, 4),
    }))

if __name__ == "__main__":
    main()
