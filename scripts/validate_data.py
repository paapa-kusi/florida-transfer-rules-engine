#!/usr/bin/env python3
"""Gate: every shipped mapping row must carry an official https source URL and an observation date, and the totals
must clear the published coverage bar. Counts come from data/ (the same rows the bundle is built from)."""
import json, pathlib, re, sys, collections

ROOT = pathlib.Path(__file__).resolve().parent.parent
MIN_DIRECT = 1500
COLLEGES = {"santa-fe", "fscj", "broward", "valencia", "miami-dade"}


def main():
    bad, counts, pairs = [], collections.Counter(), collections.defaultdict(collections.Counter)
    distinct = set()
    for path in sorted((ROOT / "data/equivalency").glob("*/*.jsonl")):
        for n, line in enumerate(path.read_text().splitlines(), 1):
            r = json.loads(line)
            where = f"{path.name}:{n}"
            if not re.match(r"^https://[^\s]+$", r.get("source_url", "")):
                bad.append((where, "source_url"))
            if not re.match(r"^\d{4}-\d{2}-\d{2}$", r.get("observed_on", "")):
                bad.append((where, "observed_on"))
            if r["origin"] not in COLLEGES or r["status"] not in ("equivalent", "no_equivalent", "unparsed"):
                continue
            kind = r.get("kind")
            if kind == "statewide-rule":
                k = "rule"
            elif kind == "tracking-prerequisite":
                k = "tracking"
            elif r["status"] == "no_equivalent":
                k = "no_equivalent"
            elif any(t.get("pseudo") for t in r["target_courses"]):
                k = "elective"
            else:
                k = "course"
            counts[k] += 1
            if k in ("course", "tracking", "rule"):
                distinct.add((r["origin"], r["destination"], tuple(sorted(c["prefix"] + c["num"] for c in r["source_courses"])), tuple(sorted(c["prefix"] + c["num"] for c in r["target_courses"]))))
            pairs[(r["origin"], r["destination"])][k] += 1
    direct = len(distinct)  # distinct (college, source course set, destination, target course set)
    print(json.dumps({"counts": counts, "direct_course_mappings": direct}, indent=1))
    for key in sorted(pairs):
        print(" ", "->".join(key), dict(pairs[key]))
    if bad:
        sys.exit(f"{len(bad)} rows missing source_url/observed_on, e.g. {bad[:3]}")
    if direct < MIN_DIRECT:
        sys.exit(f"direct mappings {direct} < {MIN_DIRECT}")
    missing = [(o, d) for o in COLLEGES for d in ("uf", "usf") if (o, d) not in pairs]
    if missing:
        sys.exit(f"missing college/destination routes: {missing}")


if __name__ == "__main__":
    main()
