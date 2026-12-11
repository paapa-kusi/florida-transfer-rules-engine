#!/usr/bin/env python3
"""Build and check the browser's factual transfer snapshot.

Build from local public-source captures with --captures DIR. Run with --check
to validate the checked-in snapshot and its receipts without a network call, or
--recapture DIR to fetch the query list in the recorded receipts into a directory.
"""

import argparse
from collections import Counter
from datetime import date, datetime, timezone
import hashlib
from html.parser import HTMLParser
import json
from pathlib import Path
import re
from time import sleep
from urllib.parse import urlsplit
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from urllib.robotparser import RobotFileParser

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "showcase/copilot/audit-data.js"
RECEIPTS = ROOT / "data/transfer/source-receipts.json"
DECLARATION = "globalThis.transferAuditData = "
UF = "University of Florida"
USF = "University of South Florida"
UCF = "University of Central Florida"
UF_BUSINESS = "Business prerequisites"
UF_CISE = "Computer Science (CISE)"
USF_LOOKUP = "https://main.d15lv3xo04q0ui.amplifyapp.com/search"
USF_SEARCH = USF_LOOKUP.rsplit("/", 1)[0] + "/api/proxy/course-equivalencies/search"
NO_EQUIVALENT = "Reviewed by USF — no equivalent course"
ORIGINS = {
    25: "Broward College",
    30: "Florida State College at Jacksonville",
    21: "Miami Dade College",
    38: "Santa Fe College",
    29: "Valencia College",
}
UF_ALIASES = {
    "FL State College at Jacksonville": ORIGINS[30],
    "Miami-Dade College": ORIGINS[21],
}
CODE = re.compile(r"([A-Z]{2,4})\s*([0-9]{3,5}[A-Z]?)")


class Tables(HTMLParser):
    """Read text cells from the official HTML tables without layout markup."""

    def __init__(self, body):
        super().__init__()
        self.tables = []
        self.row = None
        self.cell = None
        self.feed(body)

    def handle_starttag(self, tag, attrs):
        if tag == "table":
            self.tables.append([])
        elif tag == "tr":
            self.row = []
        elif tag in {"th", "td"}:
            self.cell = []

    def handle_data(self, data):
        if self.cell is not None:
            self.cell.append(data)

    def handle_endtag(self, tag):
        if tag in {"th", "td"} and self.cell is not None:
            self.row.append(" ".join("".join(self.cell).split()))
            self.cell = None
        elif tag == "tr" and self.row:
            self.tables[-1].append(self.row)
            self.row = None


def normalize_code(value):
    match = CODE.fullmatch(" ".join(value.split()).upper())
    return " ".join(match.groups()) if match else None


def bundle(value):
    courses = value.split("&")
    first = normalize_code(courses[0])
    if not first:
        raise ValueError(f"Invalid first course in {value!r}")
    prefix = first.split()[0]
    codes = [first]
    for part in courses[1:]:
        code = normalize_code(part) or normalize_code(prefix + part)
        if not code:
            raise ValueError(f"Invalid course in {value!r}")
        codes.append(code)
    return sorted(codes)


def evidence(receipt, fragment=""):
    return {
        "source_url": receipt["url"] + fragment,
        "observed_on": receipt["observed_utc"][:10],
    }


def mapping(origin, destination, courses, target, source, **fields):
    return {
        "origin": origin,
        "destination": destination,
        "courses": courses,
        "target": target,
        "status": "equivalent" if target else "no_equivalent",
        **source,
        "effective_from": None,
        "effective_to": None,
        "source_credits": None,
        "target_credits": None,
        **fields,
    }


def uf_data(captures, receipts):
    table_receipt = receipts["uf-warrington"]
    table_source = evidence(table_receipt, "#equivalent-universal-tracking-courses")
    tables = Tables((captures / "uf-warrington.html").read_text()).tables
    florida_table = next(
        table for table in tables if len(table) > 1 and table[1][0] == "Broward College"
    )
    mapped = []
    for row in florida_table[1:]:
        publisher_origin, *cells = row
        origin = UF_ALIASES.get(publisher_origin, publisher_origin)
        if origin not in ORIGINS.values():
            continue
        for target, cell in zip(florida_table[0][1:], cells, strict=True):
            mapped.append(
                mapping(
                    origin, UF, bundle(cell), normalize_code(target), table_source,
                    program=UF_BUSINESS, source_record=f"{publisher_origin} / {target}",
                )
            )
    if len(mapped) != 8 * len(ORIGINS):
        raise ValueError("UF equivalency table is missing an institution or a column")

    fscj_catalog = (captures / "fscj-acg2021.html").read_text()
    uf_catalog = (captures / "uf-acg2021.html").read_text()
    if not re.search(r"ACG\s+2021[^<]*Credit Hours:\s*3\)", fscj_catalog):
        raise ValueError("FSCJ ACG 2021 catalog hours changed")
    if not re.search(r"ACG(?:\s|&nbsp;)+2021.{0,230}4 Credits", uf_catalog):
        raise ValueError("UF ACG 2021 catalog hours changed")
    for row in mapped:
        if row["origin"] == ORIGINS[30] and row["target"] == "ACG 2021":
            row.update(
                source_credits=3,
                target_credits=4,
                credit_sources=[
                    evidence(receipts["fscj-acg2021"]),
                    evidence(receipts["uf-acg2021"]),
                ],
            )

    business_source = evidence(
        receipts["uf-business"], "#h-3-complete-your-prerequisite-courses-baba-and-bsba"
    )
    admissions_tables = Tables((captures / "uf-business.html").read_text()).tables
    admissions = next(
        table for table in admissions_tables
        if table and table[0] == ["Course Number", "Course Title"]
        and ["MAC 2233 OR MAC 2311", "Survey of Calculus OR Analytic Geometry and Calculus 1"] in table
    )
    requirements = []
    for value, _ in admissions[1:]:
        code, *alternatives = value.split(" OR ")
        if not all(normalize_code(item) for item in (code, *alternatives)):
            raise ValueError(f"Unsupported requirement expression {value!r}")
        item = {"code": code, **business_source}
        if alternatives:
            item["alternatives"] = alternatives
        requirements.append(item)
    return mapped, [{
        "destination": UF,
        "program": UF_BUSINESS,
        "courses": requirements,
        **business_source,
    }]


def effective_date(value):
    if value in {None, "", "1900-01-01", "9999-12-31"}:
        return None
    return date.fromisoformat(value).isoformat()


def cise_data(captures, receipts):
    """Join the four published physics identifiers under UF's SCNS rule."""
    sources = ("uf-cise", "uf-transfer-credit", "uf-physics", "santa-fe-physics")
    bodies = {key: (captures / f"{key}.html").read_text() for key in sources}
    program = bodies["uf-cise"]
    registrar = bodies["uf-transfer-credit"]
    santa_fe = bodies["santa-fe-physics"]
    uf = bodies["uf-physics"]
    if "same 3 letters of the prefix and last 3 numbers" not in registrar:
        raise ValueError("UF's SCNS course-identification wording changed")
    if not re.search(r"2026-2027\s+School Year", santa_fe):
        raise ValueError("Santa Fe physics catalog year changed")
    if not all(phrase in program for phrase in (
        "Completion of 3 of the 6", "Completion of 5 of the 6",
        "State College CS coursework will not meet requirements",
        "PHY 2048, PHY 2048L, PHY 2049, and PHY 2049L must be completed",
        "with C or better at time of application", "Combined Critical Tracking GPA of 2.5",
    )):
        raise ValueError("CISE prerequisite wording changed")

    registrar_source = evidence(receipts["uf-transfer-credit"])
    policy_source = evidence(receipts["uf-cise"], "#critical-tracking")
    hours_sources = [evidence(receipts[key]) for key in ("santa-fe-physics", "uf-physics")]
    mappings = []
    for code, hours in (("PHY 2048", 3), ("PHY 2048L", 1), ("PHY 2049", 3), ("PHY 2049L", 1)):
        compact_code = code.replace(" ", "")
        uf_pattern = code.replace(" ", r"\s+") + rf' [^<]+<span class="credits">{hours} Credits?'
        sf_pattern = rf'>{compact_code}&nbsp;\s*<A HREF="[^"]+"[^>]*>[^<]+</A></B>&nbsp;&nbsp;{hours}\.0'
        if not re.search(uf_pattern, uf) or not re.search(sf_pattern, santa_fe):
            raise ValueError(f"Physics identifier or catalog hours changed for {code}")
        mappings.append(mapping(
            ORIGINS[38], UF, [code], code, registrar_source,
            program=UF_CISE,
            evidence_kind="scns",
            source_credits=hours,
            target_credits=hours,
            credit_sources=hours_sources,
            source_record=f"Santa Fe College 2026–27 / {code}",
        ))
    return mappings, {
        "origin": ORIGINS[38],
        "destination": UF,
        "program": UF_CISE,
        "courses": [{"code": row["target"], **policy_source} for row in mappings],
        "scope_note": (
            "This check covers four physics courses. At application CISE requires three of "
            "six tracking courses with a C or better, including Physics I with lab. Before "
            "enrollment it requires five of six, including Physics I and II with labs. "
            "Grades and the required 2.5 tracking GPA are outside this check."
        ),
        **policy_source,
    }


def course_code(course):
    return normalize_code(f'{course["prefix"]} {course["num"]}')


def usf_mapping(record, page, receipt_key):
    sender = page["query"]["source_university_id"]
    if record["status"] != "ACTIVE" or record["accepting_university_id"] != 1:
        return None
    sources, targets = record["source_courses"], record["target_courses"]
    if not sources or any(course["university_id"] != sender for course in sources):
        return None
    source_codes = [course_code(course) for course in sources]
    if any(code is None for code in source_codes) or len(set(source_codes)) != len(sources):
        return None

    target = None
    if targets:
        if len(targets) != 1 or targets[0].get("pseudo_course") is not False:
            return None
        target = course_code(targets[0])
        if target is None or targets[0]["university_id"] != 1:
            return None
    elif record["notes"] != NO_EQUIVALENT:
        return None

    start = effective_date(record["start_date"])
    end = effective_date(record["end_date"])
    if end and start and end < start:
        return None
    observed = page["observed_utc"][:10]
    return mapping(
        ORIGINS[sender], USF, sorted(source_codes), target,
        {"source_url": USF_LOOKUP, "observed_on": observed},
        effective_from=start,
        effective_to=end,
        source_credits=record["total_source_credits"] or None,
        target_credits=(record["total_target_credits"] or None) if target else None,
        source_receipt=receipt_key,
        source_record=record["id"],
    )


def usf_data(captures):
    pages = {}
    mapped = []
    for path in sorted(captures.glob("[0-9]*.json")):
        snapshot = json.loads(path.read_text())
        receipt = snapshot["receipt"]
        if not receipt["url"].startswith(USF_SEARCH + "?"):
            raise ValueError(f"Unexpected source for {path.name}")
        pages[path.stem] = {**receipt, "row_count": len(snapshot["results"])}
        for record in snapshot["results"]:
            row = usf_mapping(record, receipt, path.stem)
            if row:
                mapped.append(row)
    return mapped, pages


def ucf_data(captures):
    capture = captures / "ucf-valencia.json"
    if not capture.exists():
        return [], None
    snapshot = json.loads(capture.read_text())
    receipt = snapshot["receipt"]
    header, *visible_rows = snapshot["rows"]
    if [header[index] for index in (0, 1, 3, 4)] != [
        "External Subject", "External Catalog", "UCF Subject", "UCF Catalog",
    ]:
        raise ValueError("Unexpected UCF lookup columns")
    mapped = {}
    excluded = Counter()
    for line_number, row in enumerate(visible_rows, 1):
        prefix, number, _, target_prefix, target_number, _ = row
        source = normalize_code(f"{prefix} {number}")
        target = normalize_code(f"{target_prefix} {target_number}")
        if not source or not target:
            excluded["missing_named_course"] += 1
            continue
        if target_prefix == "UCF" or re.fullmatch(r"[1-9]000R", target_number):
            excluded["generic_reviewed_credit"] += 1
            continue
        mapped[(source, target)] = mapping(
            ORIGINS[29], UCF, [source], target, evidence(receipt),
            source_receipt="ucf-valencia",
            source_record=line_number,
        )
    return list(mapped.values()), {
        **receipt,
        "visible_row_count": len(visible_rows),
        "excluded": dict(excluded),
    }


def mapping_identity(row):
    return (
        row["origin"], row["destination"], tuple(row["courses"]),
        row["target"], row["status"], row.get("program"),
    )


def mapping_version(row):
    return (*mapping_identity(row), row["effective_from"], row["effective_to"])


def decision_key(row):
    return (*mapping_version(row), row["source_credits"], row["target_credits"])


def write_snapshot(captures):
    sources = json.loads((captures / "html-receipts.json").read_text())
    uf_rows, requirements = uf_data(captures, sources)
    usf_rows, pages = usf_data(captures)
    ucf_rows, ucf_receipt = ucf_data(captures)
    if "uf-cise" in sources:
        cise_rows, cise_requirement = cise_data(captures, sources)
        uf_rows.extend(cise_rows)
        requirements.append(cise_requirement)
    decisions = {decision_key(row): row for row in usf_rows}
    mappings = sorted([*uf_rows, *decisions.values(), *ucf_rows], key=lambda row: (
        row["destination"], row["origin"], row["courses"], row["target"] or "",
        row["effective_from"] or "", str(row["source_record"]),
    ))
    data = {"schema": 1, "mappings": mappings, "requirements": requirements}
    used_pages = {row["source_receipt"] for row in mappings if row["destination"] == USF}
    receipts = {
        "sources": {name: receipt for name, receipt in sources.items() if name != "usf-programs"},
        "usf_lookup_pages": {key: pages[key] for key in sorted(used_pages)},
    }
    if ucf_receipt:
        receipts["ucf_valencia"] = ucf_receipt
    validate(data, receipts)
    OUTPUT.write_text(
        "// Generated from official public-source captures by scripts/import_transfer_sources.py.\n"
        + DECLARATION + '{"schema":1,"mappings":[\n'
        + ",\n".join(json.dumps(row, separators=(",", ":")) for row in mappings)
        + '\n],"requirements":' + json.dumps(requirements, separators=(",", ":"))
        + "};\n"
    )
    RECEIPTS.parent.mkdir(parents=True, exist_ok=True)
    RECEIPTS.write_text(json.dumps(receipts, indent=2) + "\n")


def require_valid_evidence(entry):
    url = urlsplit(entry["source_url"])
    if url.scheme != "https" or not url.netloc:
        raise ValueError(f"Missing public HTTPS evidence for {entry}")
    date.fromisoformat(entry["observed_on"])


def recapture(captures, receipts):
    """Re-observe the receipt queries without mutating the shipped snapshot."""
    captures.mkdir(parents=True, exist_ok=True)
    robots = {}

    def fetch(url, query=None):
        split = urlsplit(url)
        host = f"{split.scheme}://{split.netloc}"
        if host not in robots:
            robot_url = f"{host}/robots.txt"
            rules = RobotFileParser(robot_url)
            try:
                with urlopen(robot_url, timeout=15) as response:
                    rules.parse(response.read().decode().splitlines())
            except HTTPError as error:
                if error.code != 404:
                    raise
                rules.allow_all = True
            robots[host] = rules
        if not robots[host].can_fetch("*", url):
            raise ValueError(f"Publisher robots rules disallow {url}")
        request = Request(url)
        if query is not None:
            request.add_header("Content-Type", "application/json")
            request.data = json.dumps(query).encode()
        with urlopen(request, timeout=15) as response:
            body = response.read()
        if not body:
            raise ValueError(f"Empty response from {url}")
        return body, {
            "url": url,
            "observed_utc": datetime.now(timezone.utc).isoformat(),
            "sha256": hashlib.sha256(body).hexdigest(),
        }

    source_receipts = {}
    for name, old in receipts["sources"].items():
        body, source_receipts[name] = fetch(old["url"])
        (captures / f"{name}.html").write_bytes(body)
    (captures / "html-receipts.json").write_text(json.dumps(source_receipts))
    for key, old in receipts["usf_lookup_pages"].items():
        body, receipt = fetch(old["url"], old["query"])
        page = json.loads(body)
        page["receipt"] = {**receipt, "query": old["query"]}
        (captures / f"{key}.json").write_text(json.dumps(page))
        sleep(0.5)


def validate(data, receipts):
    rows = data["mappings"]
    identities = {mapping_identity(row) for row in rows}
    by_disposition = Counter(identity[4] for identity in identities)
    if data["schema"] != 1 or by_disposition["equivalent"] < 1500:
        raise ValueError(f"Expected 1500 distinct positive mappings, found {by_disposition}")
    if len({decision_key(row) for row in rows}) != len(rows):
        raise ValueError("Duplicate equivalency decisions")
    summary = Counter((row["origin"], row["destination"], row["status"]) for row in rows)
    for row in rows:
        require_valid_evidence(row)
        if row["status"] not in {"equivalent", "no_equivalent"}:
            raise ValueError(f"Unexpected status in {row}")
        if (row["target"] is not None) != (row["status"] == "equivalent"):
            raise ValueError(f"Target does not match disposition in {row}")
        if not row["courses"] or any(not normalize_code(code) for code in row["courses"]):
            raise ValueError(f"Invalid source courses in {row}")
        if row["destination"] == USF:
            receipt = receipts["usf_lookup_pages"][row["source_receipt"]]
            if receipt["observed_utc"][:10] != row["observed_on"]:
                raise ValueError(f"USF row observation does not match its receipt in {row}")
            if ORIGINS[receipt["query"]["source_university_id"]] != row["origin"]:
                raise ValueError(f"USF row origin does not match its receipt in {row}")
        if row["destination"] == UCF:
            receipt = receipts["ucf_valencia"]
            if evidence(receipt) != {field: row[field] for field in ("source_url", "observed_on")}:
                raise ValueError(f"UCF row does not match its receipt in {row}")
            if not 1 <= row["source_record"] <= receipt["visible_row_count"]:
                raise ValueError(f"UCF row is out of bounds in {row}")
        for source in row.get("credit_sources", []):
            require_valid_evidence(source)
    for requirement in data["requirements"]:
        require_valid_evidence(requirement)
        for course in requirement["courses"]:
            require_valid_evidence(course)

    if {row["origin"] for row in rows} != set(ORIGINS.values()):
        raise ValueError("Unexpected origin coverage")
    for origin in ORIGINS.values():
        if not summary[origin, UF, "equivalent"] or not summary[origin, USF, "equivalent"]:
            raise ValueError(f"Missing coverage for {origin}")
    if not any(row["status"] == "no_equivalent" for row in rows):
        raise ValueError("No explicit no-equivalent records were retained")
    for key, count in sorted(summary.items()):
        print(" | ".join(key), count)
    print(f"{len(rows)} decision records, {len(identities)} distinct mapping identities")
    print(f'{by_disposition["equivalent"]} equivalent, {by_disposition["no_equivalent"]} explicitly no equivalent')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    operation = parser.add_mutually_exclusive_group(required=True)
    operation.add_argument("--check", action="store_true")
    operation.add_argument("--captures", type=Path)
    operation.add_argument("--recapture", type=Path)
    args = parser.parse_args()
    if args.captures:
        write_snapshot(args.captures)
    elif args.recapture:
        recapture(args.recapture, json.loads(RECEIPTS.read_text()))
    else:
        serialized = OUTPUT.read_text().split(DECLARATION, 1)[1].rstrip().removesuffix(";")
        validate(json.loads(serialized), json.loads(RECEIPTS.read_text()))


if __name__ == "__main__":
    main()
