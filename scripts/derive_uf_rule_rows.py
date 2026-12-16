#!/usr/bin/env python3
"""Derive UF equivalents for CISE/CLAS requirement courses from UF's published statewide-numbering rule.

UF Undergraduate Catalog, Admission (https://catalog.ufl.edu/UGRD/admission/): courses from Florida public colleges
"generally adhere to the Statewide Course Numbering System. If the prefix (first three letters) and the last three digits
of the course number are the same, then the course is considered equivalent."
We apply that rule ONLY to (a) UF requirement courses in data/requirements/uf-*.json (not Warrington, which publishes its
own per-college table) and (b) college courses that really exist in that college's published lookup (data/equivalency/usf).
The same statewide numbering applies to USF: its selective-major page (https://www.usf.edu/admissions/transfer/admission-information/major-requirements.aspx)
lists most prerequisites in SCNS "x" notation (e.g. "ACG x021, ACG x022, ACG x001 AND ACG x011"), so a college course with the same
prefix and last three digits satisfies that program requirement. Codes the page names in full (CS programming courses, MAC 2230)
are marked "exact" in data/requirements and match only that code. These rows are program-scoped: they answer "does this meet the
program prerequisite", never "how does USF's equivalency lookup post this course" (that stays the lookup's own row).
A college "C" course (combined lecture+lab) mapping to a UF lecture+lab pair is flagged inferred.
COP 3502C is skipped: CISE states State College CS coursework will not meet it.
"""
import json, re, pathlib, glob

ROOT = pathlib.Path(__file__).resolve().parent.parent
RULE_URL = "https://catalog.ufl.edu/UGRD/admission/"
RULE_TEXT = ("UF catalog: Florida public college courses with the same prefix and last three digits are equivalent "
             "(Statewide Course Numbering System).")
COLLEGES = {"santa-fe": "Santa Fe College", "fscj": "Florida State College at Jacksonville", "broward": "Broward College",
            "valencia": "Valencia College", "miami-dade": "Miami Dade College"}
SKIP = {"COP3502C"}
# Date the two rule pages were last read by a person. Change it only after reading them again, never on a rebuild.
RULE_OBSERVED = "2026-12-11"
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
    # courses the college's own current catalog lists, even when the USF lookup has no row for them (data/courses/college-catalog-codes.json)
    cat_path = ROOT / "data/courses/college-catalog-codes.json"
    if cat_path.exists():
        cat = json.loads(cat_path.read_text())["colleges"]
        for key, book in books.items():
            for code in cat.get(key, {}).get("codes", []):
                m = PAT.match(code)
                if m and code not in book:
                    book[code] = {"prefix": code[:3], "num": code[3:], "credits": None}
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
    observed = RULE_OBSERVED
    books = college_books()
    rows = {}
    for dest, url, text, out_path in DESTS:
        derive(dest, url, text, books, rows, observed)
        out = ROOT / out_path
        mine = {k: v for k, v in rows.items() if v["destination"] == dest}
        out.write_text("".join(json.dumps(r, sort_keys=True) + "\n" for r in mine.values()))
        print(dest, len(mine), "rule-derived rows")


def derive(dest, rule_url, rule_text, books, rows, observed):
    global RULE_URL, RULE_TEXT
    RULE_URL, RULE_TEXT = rule_url, rule_text
    uf_credits = json.loads((ROOT / f"data/courses/{dest}-credits.json").read_text())
    for path in sorted((ROOT / "data/requirements").glob(f"{dest}-*.json")):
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
                exact = {c["prefix"] + c["num"] for c in opt["courses"] if c.get("exact")}
                bundle = len(ucodes) > 1 and not any(u.endswith("L") for u in ucodes)
                canon = [c["prefix"] + c["num"] for c in r["options"][0]["courses"]]
                for key, book in books.items():
                    if bundle:
                        # one option made of several lecture courses (ACG x001 AND ACG x011): a single bundle row onto the
                        # requirement's canonical course; the parts alone never satisfy it (same model as Warrington's "&" cells)
                        parts = [find(book, u, parse(u)[3])[:1] for u in ucodes]
                        if all(parts) and not any(u in SKIP for u in ucodes):
                            add(rows, req, key, [x[0] for x in parts], canon if len(canon) == 1 else ucodes, uf_credits, observed, inferred=False)
                        continue
                    for u in ucodes:
                        if u in SKIP:
                            continue
                        p = parse(u)
                        if u in exact:  # the page names this code itself: no other level digit or "C" variant
                            if u in book:
                                add(rows, req, key, [book[u]], [u], uf_credits, observed, inferred=False)
                            continue
                        for c in find(book, u, p[3])[:1]:
                            add(rows, req, key, [c], [u], uf_credits, observed, inferred=False)
                        # a college "C" variant (combined lecture/lab or computer-lab section) of the same statewide-numbered
                        # course (Valencia ACG 2021C for ACG x021): accepted when the option has no lab partner, flagged inferred
                        if p[3] == "" and u + "L" not in ucodes:
                            for c in find(book, u, "C")[:1]:
                                add(rows, req, key, [c], [u], uf_credits, observed, inferred=True)
                    lab = [u for u in ucodes if u.endswith("L")]
                    for lec in [u for u in ucodes if lab and u + "L" in ucodes]:
                        for c in find(book, lec, "C")[:1]:
                            add(rows, req, key, [c], [lec, lec + "L"], uf_credits, observed, inferred=True)


DESTS = [
    ("uf", RULE_URL, RULE_TEXT, "data/equivalency/uf/statewide-rule.jsonl"),
    ("usf", "https://www.usf.edu/admissions/transfer/admission-information/major-requirements.aspx",
     "USF selective-major page: prerequisites are listed in Statewide Course Numbering System notation (ACG x021 etc.); "
     "a Florida public college course with the same prefix and last three digits satisfies the requirement.",
     "data/equivalency/usf/statewide-rule.jsonl"),
]


def add(rows, req, key, src, tgt, uf_credits, observed, inferred):
    ts = [{"prefix": t[:3], "num": t[3:]} for t in tgt]
    ss = [{"prefix": c["prefix"], "num": c["num"]} for c in src]
    rid = f"{req['destination']}-rule-{req['program']}-{key}-{'+'.join(c['prefix']+c['num'] for c in src)}->{'+'.join(tgt)}"
    tc = [uf_credits.get(t, {}).get("credits") for t in tgt]
    rows[rid] = {
        "id": rid, "origin": key, "origin_name": COLLEGES[key], "destination": req["destination"], "program": req["program"],
        "source_courses": ss, "target_courses": ts, "status": "equivalent", "kind": "statewide-rule",
        "inferred": inferred,
        "source_credits": sum(c["credits"] or 0 for c in src) if all(c["credits"] is not None for c in src) else None,
        "target_credits": sum(tc) if all(isinstance(x, (int, float)) for x in tc) else None,
        "raw_cell": RULE_TEXT + (" Combined lecture/lab course matched to UF lecture + lab (inferred)." if inferred else ""),
        "effective_from": None, "effective_to": None, "source_url": RULE_URL, "observed_on": observed,
    }


if __name__ == "__main__":
    main()
