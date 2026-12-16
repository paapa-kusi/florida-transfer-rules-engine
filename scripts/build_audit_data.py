#!/usr/bin/env python3
"""Compile data/ (cited source rows) into the browser bundle audit/data/*.js and a measured manifest.

Reads  data/equivalency/<destination>/*.jsonl   one row per published equivalency (see ingest_*.py)
       data/requirements/<destination>-<program>.json
       data/courses/<destination>-credits.json  (destination course credits)
Writes audit/data/manifest.js, audit/data/pair-<origin>__<destination>.js, audit/data/req-<destination>__<program>.js
Every number in the manifest is counted from the rows actually shipped.
"""
import json, re, pathlib, collections

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
OUT = ROOT / "audit" / "data"

COLLEGES = {"santa-fe": "Santa Fe College", "fscj": "Florida State College at Jacksonville", "broward": "Broward College",
            "valencia": "Valencia College", "miami-dade": "Miami Dade College"}
DESTINATIONS = {"uf": "University of Florida", "usf": "University of South Florida"}


def code(c):
    # the same normalisation the page applies to what a student types (audit/engine.js norm)
    return re.sub(r"[^A-Z0-9]", "", (c["prefix"] + c["num"]).upper())


def row_kind(rec):
    if rec.get("kind") == "tracking-prerequisite":
        return "tracking"
    if rec.get("kind") == "statewide-rule":
        return "rule"
    if rec["status"] == "equivalent" and any(t.get("pseudo") for t in rec["target_courses"]):
        return "elective"
    return "course"


def load_rows():
    for path in sorted((DATA / "equivalency").glob("*/*.jsonl")):
        for line in path.read_text().splitlines():
            rec = json.loads(line)
            if rec["origin"] in COLLEGES and rec["status"] in ("equivalent", "no_equivalent"):
                yield rec


def compact(rec):
    src = [code(c) for c in rec["source_courses"]]
    tgt = [code(c) for c in rec["target_courses"]]
    if not src:
        return None
    row = {"id": rec["id"], "src": src, "tgt": tgt, "st": rec["status"], "kind": row_kind(rec),
           "tc": rec.get("target_credits"), "prog": rec.get("program"), "inf": True if rec.get("inferred") else None, "exact": True if rec.get("exact") else None,
           "from": rec.get("effective_from"), "to": rec.get("effective_to"),
           "url": rec["source_url"], "obs": rec["observed_on"]}
    note = rec.get("raw_cell") or (None if rec.get("notes", "").startswith(("Transfer from", "Reviewed by")) else rec.get("notes"))
    if note and note != " ".join(src):
        row["note"] = note
    if rec["status"] == "equivalent" and rec["target_courses"] and "name" in rec["target_courses"][0]:
        row["tn"] = [t["name"] for t in rec["target_courses"]]
    return {k: v for k, v in row.items() if v is not None}


def verified_credits():
    """Sending-course credit hours verified against the college's own catalog. USF's lookup record carries
    unreliable sending credits (it listed 3 for many 4- and 5-credit courses), so those are never shown."""
    path = DATA / "courses" / "college-credit-checks.json"
    if not path.exists():
        return {}
    return {(r["origin"], r["code"]): r["catalog_credits"] for r in json.loads(path.read_text())
            if r["status"] == "verified" and r["catalog_credits"] is not None}


def course_book(rows_raw, origin):
    book, ok = {}, verified_credits()
    for rec in rows_raw:
        for c in rec["source_courses"]:
            if "name" in c:
                k = code(c)
                book.setdefault(k, {"n": c["name"], **({"c": ok[(origin, k)]} if (origin, k) in ok else {})})
    return book


def js(name, value):
    return f"(window.TPA=window.TPA||{{pairs:{{}},reqs:{{}}}}).{name}={json.dumps(value, separators=(',', ':'), sort_keys=True)};\n"


def presets(manifest):
    """Real-student presets; each must name a shipped route+program and only courses that exist in that route."""
    out = []
    for p in json.loads((DATA / "presets.json").read_text()):
        pair = OUT / f"pair-{p['origin']}__{p['destination']}.js"
        assert pair.exists() and f"{p['destination']}__{p['program']}" in manifest["programs"], p
        text = pair.read_text()
        for c in p["courses"]:
            assert f'"{c}"' in text, (p["label"], c)
        out.append(p)
    return out


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for old in OUT.glob("*.js"):
        old.unlink()
    raw = collections.defaultdict(list)
    for rec in load_rows():
        raw[(rec["origin"], rec["destination"])].append(rec)
    college_credits = collections.defaultdict(dict)  # origin -> course book from any destination's lookup
    for (origin, _), recs in raw.items():
        for k, v in course_book(recs, origin).items():
            college_credits[origin].setdefault(k, v)

    manifest = {"latest_observed_on": max(r["observed_on"] for recs in raw.values() for r in recs), "colleges": COLLEGES, "destinations": DESTINATIONS,
                "pairs": {}, "programs": {}, "counts": collections.Counter()}
    catalogs = json.loads((DATA / "courses" / "college-catalog-codes.json").read_text())["colleges"]
    conditions = json.loads((DATA / "courses" / "college-conditions.json").read_text())
    assert all(c["url"].startswith("https://") and c["observed_on"] and c["basis"] for c in conditions)
    for (origin, dest), recs in sorted(raw.items()):
        rows = [r for r in map(compact, recs) if r]
        used = {c for r in rows for c in r["src"]}
        # every course the college is known to offer (name, credit hours) so students can list any course
        courses = {k: v for k, v in college_credits[origin].items() if k in used or dest == "uf"}
        (OUT / f"pair-{origin}__{dest}.js").write_text(js(f'pairs["{origin}__{dest}"]', {
            "origin": origin, "destination": dest, "rows": rows, "courses": courses,
            # codes the college's current catalog lists: only these are ever suggested for registration
            "offered": sorted(catalogs[origin]["codes"]),
            # grade conditions the college itself puts on a course, recorded only where a source was read
            "conditions": [c for c in conditions if c["origin"] == origin]}))
        kinds = collections.Counter(r["kind"] if r["st"] == "equivalent" else "no_equivalent" for r in rows)
        manifest["pairs"][f"{origin}__{dest}"] = {"rows": len(rows), **kinds}
        manifest["counts"].update(kinds)
        manifest["counts"]["rows"] += len(rows)

    credits = {}
    for path in (DATA / "courses").glob("*-credits.json"):
        credits[path.name.split("-")[0]] = json.loads(path.read_text())
    for path in sorted((DATA / "requirements").glob("*.json")):
        req = json.loads(path.read_text())
        dest, prog = req["destination"], req["program"]
        book = credits.get(dest, {})
        reqs = []
        for r in req["requirements"]:
            opts = [{"courses": [code(c) for c in o["courses"]], **{k: o[k] for k in ("doubt", "note") if k in o}} for o in r["options"]]
            # each way of meeting a requirement is compared with the credit hours of its own destination courses;
            # the requirement's stated hours stand in only for the first (native) option when the courses are not listed
            for i, o in enumerate(opts):
                # zero is the lookup's placeholder for "not recorded", never a course's credit value
                if all(c in book and isinstance(book[c]["credits"], (int, float)) and book[c]["credits"] > 0 for c in o["courses"]):
                    o["credits"] = sum(book[c]["credits"] for c in o["courses"])
                elif i == 0 and r.get("credits") is not None:
                    o["credits"] = r["credits"]
            reqs.append({k: v for k, v in {"id": r["id"], "label": r["label"], "options": opts,
                                           "min_grade": r.get("min_grade"), "url": r.get("source_url"), "notes": r.get("notes") or None}.items() if v is not None})
        payload = {k: req.get(k) for k in ("destination", "program", "label", "college", "catalog_year", "source_url", "observed_on", "min_gpa", "notes", "apply", "apply_sources", "apply_observed_on")}
        payload["requirements"] = reqs
        (OUT / f"req-{dest}__{prog}.js").write_text(js(f'reqs["{dest}__{prog}"]', payload))
        manifest["programs"][f"{dest}__{prog}"] = {"label": req["label"], "destination": dest, "program": prog,
                                                  "requirements": len(reqs)}
    manifest["counts"] = dict(manifest["counts"])
    manifest["presets"] = presets(manifest)
    (OUT / "manifest.js").write_text(f"window.TPA_MANIFEST={json.dumps(manifest, separators=(',', ':'), sort_keys=True)};\n")
    print(json.dumps(manifest["counts"]), len(manifest["pairs"]), "pairs", len(manifest["programs"]), "programs")


if __name__ == "__main__":
    main()
