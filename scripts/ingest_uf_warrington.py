#!/usr/bin/env python3
"""Ingest UF Warrington's published business-prerequisite (tracking) course-equivalency matrix.

Source page: the matrix lists, per Florida sending school, the course that satisfies each UF tracking prerequisite.
A cell like "ACG 2001 & 2011" is a bundle (both courses together satisfy the UF course).
Output: data/equivalency/uf/warrington.jsonl (all Florida community/state colleges on the page).
"""
import json, re, html, datetime, urllib.request, pathlib

URL = "https://warrington.ufl.edu/current-students/undergraduate/advising/course-equivalencies/"
OUT = pathlib.Path(__file__).resolve().parent.parent / "data" / "equivalency" / "uf" / "warrington.jsonl"
KEYS = {"Broward College": "broward", "Santa Fe College": "santa-fe", "FL State College at Jacksonville": "fscj",
        "Valencia College": "valencia", "Miami-Dade College": "miami-dade"}


def cell_courses(text):
    """'ACG 2001 & 2011' -> [ACG2001, ACG2011]; 'MAC 2233' -> [MAC2233]; 'N/A' -> []"""
    text = html.unescape(re.sub(r"<.*?>", " ", text)).replace("\xa0", " ").strip()
    out, prefix = [], None
    for tok in re.split(r"\s*(?:&|/|,|\band\b)\s*", text):
        m = re.fullmatch(r"([A-Z]{3,4})?\s*(\d{4}[A-Z]?)", tok.strip())
        if not m:
            return text, []  # unparseable (e.g. N/A or prose): caller keeps raw text
        prefix = m.group(1) or prefix
        out.append({"prefix": prefix, "num": m.group(2)})
    return text, out


def main():
    req = urllib.request.Request(URL, headers={"user-agent": "transfer-pathway-research/1.0"})
    page = urllib.request.urlopen(req, timeout=60).read().decode()
    observed = datetime.date.today().isoformat()
    table = re.findall(r"<table.*?</table>", page, re.S)[0]  # "Florida community and state" colleges
    rows = [[re.sub(r"<.*?>", "", c) for c in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", r, re.S)]
            for r in re.findall(r"<tr>(.*?)</tr>", table, re.S)]
    head = [html.unescape(h).strip() for h in rows[0]]
    recs = []
    for row in rows[1:]:
        school = html.unescape(row[0]).strip()
        for target_text, cell in zip(head[1:], row[1:]):
            raw, courses = cell_courses(cell)
            tp, tn = target_text.split()
            rec = {"origin_name": school, "origin": KEYS.get(school, re.sub(r"\W+", "-", school.lower())),
                   "destination": "uf", "program": "warrington-business",
                   "target_courses": [{"prefix": tp, "num": tn}], "source_courses": courses, "raw_cell": raw,
                   "status": "equivalent" if courses else "unparsed", "kind": "tracking-prerequisite",
                   "effective_from": None, "effective_to": None, "source_url": URL + "#equivalent-universal-tracking-courses",
                   "observed_on": observed}
            rec["id"] = f"uf-warr-{rec['origin']}-{tp}{tn}"
            recs.append(rec)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("".join(json.dumps(r, sort_keys=True) + "\n" for r in recs))
    bad = [r for r in recs if r["status"] != "equivalent"]
    print(f"{len(recs)} cells, {len(bad)} unparsed:", [(r['origin_name'], r['raw_cell']) for r in bad][:10])


if __name__ == "__main__":
    main()
