#!/usr/bin/env python3
"""Derive UF equivalents for CISE/CLAS requirement courses from UF's published statewide-numbering rule.

UF Undergraduate Catalog, Admission (https://catalog.ufl.edu/UGRD/admission/): courses from Florida public colleges
"generally adhere to the Statewide Course Numbering System. If the prefix (first three letters) and the last three digits
of the course number are the same, then the course is considered equivalent."
We apply that rule ONLY to (a) UF requirement courses in data/requirements/uf-*.json (not Warrington, which publishes its
own per-college table) and (b) college courses that really exist in that college's published lookup (data/equivalency/usf).
A college "C" course (combined lecture+lab) mapping to a UF lecture+lab pair is flagged inferred.
COP 3502C is skipped: CISE states State College CS coursework will not meet it.
"""
import json, re, pathlib, datetime, glob

ROOT = pathlib.Path(__file__).resolve().parent.parent
RULE_URL = "https://catalog.ufl.edu/UGRD/admission/"
RULE_TEXT = ("UF catalog: Florida public college courses with the same prefix and last three digits are equivalent "
             "(Statewide Course Numbering System).")
COLLEGES = {"santa-fe": "Santa Fe College", "fscj": "Florida State College at Jacksonville", "broward": "Broward College",
            "valencia": "Valencia College", "miami-dade": "Miami Dade College"}
SKIP = {"COP3502C"}
PAT = re.compile(r"^([A-Z]{3})(\d)(\d{3})([A-Z]?)$")


def parse(code):
    m = PAT.match(code)
    return m.groups() if m else None


def college_books():
    books = {}
    for key in COLLEGES:
        book = {}
        for line in (ROOT / "data/equivalency/usf" / f"{key}.jsonl").read_text().splitlines():
            for c in json.loads(line)["source_courses"]:
                book[c["prefix"] + c["num"]] = {"prefix": c["prefix"], "num": c["num"], "credits": c.get("credits")}
        books[key] = book
    return books


def find(book, uf_code, suffix_want):
    """College courses with same prefix + last three digits and the wanted suffix."""
    p = parse(uf_code)
    out = []
    for code, c in book.items():
        q = parse(code)
        if q and q[0] == p[0] and q[2] == p[2] and q[3] == suffix_want:
            out.append(c)
    return sorted(out, key=lambda c: (c["num"][0] != p[1], c["num"]))  # same level digit first


def main():
    observed = datetime.date.today().isoformat()
    books = college_books()
    uf_credits = json.loads((ROOT / "data/courses/uf-credits.json").read_text())
    rows = {}
    for path in sorted((ROOT / "data/requirements").glob("uf-*.json")):
        req = json.loads(path.read_text())
        # Warrington publishes its own per-college table (data/equivalency/uf/warrington.jsonl); the numbering rule
        # fills in only requirement options that the table has no column for (e.g. MAC 2311 as the calculus option).
        table = set()
        if req["program"] == "warrington-business":
            for line in (ROOT / "data/equivalency/uf/warrington.jsonl").read_text().splitlines():
                table.update(c["prefix"] + c["num"] for c in json.loads(line)["target_courses"])
        for r in req["requirements"]:
            for opt in r["options"]:
                ucodes = [c["prefix"] + c["num"] for c in opt["courses"] if c["prefix"] + c["num"] not in table]
                for key, book in books.items():
                    for u in ucodes:
                        if u in SKIP:
                            continue
                        p = parse(u)
                        for c in find(book, u, p[3])[:1]:
                            add(rows, req, key, [c], [u], uf_credits, observed, inferred=False)
                    lab = [u for u in ucodes if u.endswith("L")]
                    for lec in [u for u in ucodes if lab and u + "L" in ucodes]:
                        for c in find(book, lec, "C")[:1]:
                            add(rows, req, key, [c], [lec, lec + "L"], uf_credits, observed, inferred=True)
    out = ROOT / "data/equivalency/uf/statewide-rule.jsonl"
    out.write_text("".join(json.dumps(r, sort_keys=True) + "\n" for r in rows.values()))
    print(len(rows), "rule-derived rows")


def add(rows, req, key, src, tgt, uf_credits, observed, inferred):
    ts = [{"prefix": t[:3], "num": t[3:]} for t in tgt]
    ss = [{"prefix": c["prefix"], "num": c["num"]} for c in src]
    rid = f"uf-rule-{req['program']}-{key}-{'+'.join(c['prefix']+c['num'] for c in src)}->{'+'.join(tgt)}"
    tc = [uf_credits.get(t, {}).get("credits") for t in tgt]
    rows[rid] = {
        "id": rid, "origin": key, "origin_name": COLLEGES[key], "destination": "uf", "program": req["program"],
        "source_courses": ss, "target_courses": ts, "status": "equivalent", "kind": "statewide-rule",
        "inferred": inferred,
        "source_credits": sum(c["credits"] or 0 for c in src) if all(c["credits"] is not None for c in src) else None,
        "target_credits": sum(tc) if all(isinstance(x, (int, float)) for x in tc) else None,
        "raw_cell": RULE_TEXT + (" Combined lecture/lab course matched to UF lecture + lab (inferred)." if inferred else ""),
        "effective_from": None, "effective_to": None, "source_url": RULE_URL, "observed_on": observed,
    }


if __name__ == "__main__":
    main()
