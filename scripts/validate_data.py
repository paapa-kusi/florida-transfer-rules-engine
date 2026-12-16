#!/usr/bin/env python3
"""Gate: every shipped mapping row must carry an official https source URL and an observation date, and the totals
must clear the published coverage bar. Counts come from data/ (the same rows the bundle is built from)."""
import collections, datetime, json, pathlib, re, sys, urllib.parse

ROOT = pathlib.Path(__file__).resolve().parent.parent
MIN_DIRECT = 1500
COLLEGES = {"santa-fe", "fscj", "broward", "valencia", "miami-dade"}
# the only sites a mapping row may cite: the lookup USF publishes, and the universities' and colleges' own pages
OFFICIAL_HOSTS = {"main.d15lv3xo04q0ui.amplifyapp.com", "www.usf.edu", "catalog.usf.edu", "catalog.ufl.edu", "warrington.ufl.edu",
                  "www.advising.ufl.edu", "cise.ufl.edu", "cpm.flvc.org", "catalog.broward.edu", "catalog.sfcollege.edu",
                  "mdc.curricunet.com", "catalog.valenciacollege.edu", "catalog.fscj.edu"}


def real_past_date(text):
    try:
        return bool(re.match(r"^\d{4}-\d{2}-\d{2}$", text)) and datetime.date.fromisoformat(text) <= datetime.date.today()
    except ValueError:
        return False


def main():
    bad, counts, pairs = [], collections.Counter(), collections.defaultdict(collections.Counter)
    distinct = {}
    code = lambda c: re.sub(r"[^A-Z0-9]", "", (c["prefix"] + c["num"]).upper())  # the same normalisation the bundle uses
    for path in sorted((ROOT / "data/equivalency").glob("*/*.jsonl")):
        for n, line in enumerate(path.read_text().splitlines(), 1):
            r = json.loads(line)
            where = f"{path.name}:{n}"
            url = urllib.parse.urlsplit(r.get("source_url", ""))
            if url.scheme != "https" or url.netloc not in OFFICIAL_HOSTS:
                bad.append((where, "source_url"))
            if not real_past_date(r.get("observed_on", "")):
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
                key = (r["origin"], r["destination"], tuple(sorted(map(code, r["source_courses"]))), tuple(sorted(map(code, r["target_courses"]))))
                # best support wins: listed by a source, named on the program page, derived by the rule; doubted and assumed do not count
                basis = "rule_inferred" if r.get("inferred") else "rule_doubted" if r.get("doubted") else "named" if r.get("exact") else "rule" if k == "rule" else "listed"
                distinct[key] = min(distinct.get(key, basis), basis)  # listed < named < rule < rule_doubted < rule_inferred
            pairs[(r["origin"], r["destination"])][k] += 1
    direct = len(distinct)  # distinct (college, source course set, destination, target course set)
    by_basis = collections.Counter(distinct.values())
    print(json.dumps({"counts": counts, "direct_course_mappings": direct, "by_basis": by_basis}, indent=1))
    for key in sorted(pairs):
        print(" ", "->".join(key), dict(pairs[key]))
    if bad:
        sys.exit(f"{len(bad)} rows missing source_url/observed_on, e.g. {bad[:3]}")
    cited = direct - by_basis["rule_inferred"] - by_basis["rule_doubted"]
    if cited < MIN_DIRECT:
        sys.exit(f"direct mappings without assumed or doubted matches {cited} < {MIN_DIRECT}")
    missing = [(o, d) for o in COLLEGES for d in ("uf", "usf") if (o, d) not in pairs]
    if missing:
        sys.exit(f"missing college/destination routes: {missing}")


if __name__ == "__main__":
    main()
