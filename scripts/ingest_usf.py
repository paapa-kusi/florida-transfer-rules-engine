#!/usr/bin/env python3
"""Ingest USF's public course-equivalency lookup for the five supported Florida colleges.

Source: USF "Transfer Course Equivalency" public lookup (robots.txt allows all). Each row is a published
*preliminary* equivalency (USF's wording), not an individual transcript decision.
Output: data/equivalency/usf/<college>.jsonl  (one normalized record per published row, raw fields kept).
Rate limit: >=1.2 s between requests. Re-runnable; overwrites output.
"""
import json, sys, time, datetime, urllib.request, pathlib

BASE = "https://main.d15lv3xo04q0ui.amplifyapp.com"
SEARCH = BASE + "/api/proxy/course-equivalencies/search"
LOOKUP_PAGE = BASE + "/search"
USF_ID = 1
COLLEGES = {  # key -> (USF source_university_id, display name)
    "santa-fe": (38, "Santa Fe College"),
    "fscj": (30, "Florida State College at Jacksonville"),
    "broward": (25, "Broward College"),
    "valencia": (29, "Valencia College"),
    "miami-dade": (21, "Miami Dade College"),
}
OUT = pathlib.Path(__file__).resolve().parent.parent / "data" / "equivalency" / "usf"
LIMIT = 50


def post(body, skip):
    url = f"{SEARCH}?skip={skip}&limit={LIMIT}"
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={
        "content-type": "application/json", "user-agent": "transfer-pathway-research/1.0"})
    for attempt in range(5):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.load(r), url
        except Exception as exc:  # 502s happen; back off
            print("retry", attempt, exc, file=sys.stderr)
            time.sleep(20 + attempt * 30)
    raise RuntimeError(f"giving up on {url} skip={skip}")


def course(c):
    return {"prefix": c["prefix"], "num": c["num"], "name": c["name"], "credits": c["credit_hours"],
            "pseudo": bool(c.get("pseudo_course"))}


def normalize(row, key, name, retrieved):
    src = [course(c) for c in row["source_courses"]]
    tgt = [course(c) for c in row["target_courses"]]
    return {
        "id": f"usf-{row['id']}", "origin": key, "origin_name": name, "destination": "usf",
        "destination_name": "University of South Florida",
        "source_courses": src, "target_courses": tgt,
        "source_credits": row.get("total_source_credits"), "target_credits": row.get("total_target_credits"),
        "status": "equivalent" if tgt else "no_equivalent",
        "notes": row.get("notes"), "min_grade": row.get("min_grade"),
        "effective_from": None if row.get("start_date") in (None, "1900-01-01") else row["start_date"],
        "effective_to": row.get("end_date"), "record_status": row.get("status"),
        "published_created_at": row.get("created_at"),
        "source_url": LOOKUP_PAGE, "observed_on": retrieved,
    }


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    retrieved = datetime.date.today().isoformat()
    only = set(sys.argv[1:]) or set(COLLEGES)
    for key, (uid, name) in COLLEGES.items():
        if key not in only:
            continue
        body = {"source_university_id": uid, "target_university_id": USF_ID, "sort_by": "source_course"}
        rows, skip, total = [], 0, None
        while total is None or skip < total:
            data, _ = post(body, skip)
            total = data["metadata"]["total_items"]
            rows.extend(data["results"])
            skip += LIMIT
            time.sleep(1.2)
        seen, uniq = set(), []
        for r in rows:
            if r["id"] not in seen:
                seen.add(r["id"]); uniq.append(r)
        recs = [normalize(r, key, name, retrieved) for r in uniq]
        with open(OUT / f"{key}.jsonl", "w") as f:
            for rec in recs:
                f.write(json.dumps(rec, sort_keys=True) + "\n")
        eq = sum(r["status"] == "equivalent" for r in recs)
        print(f"{key}: published={total} fetched={len(rows)} unique={len(recs)} equivalent={eq} no_equivalent={len(recs)-eq}")


if __name__ == "__main__":
    main()
