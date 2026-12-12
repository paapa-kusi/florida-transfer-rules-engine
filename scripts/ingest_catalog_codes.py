#!/usr/bin/env python3
"""Build data/courses/college-catalog-codes.json: every course code each sending
college's current catalog lists, with the source URL it came from.

Usage:
    python3 scripts/ingest_catalog_codes.py                 # all five colleges
    python3 scripts/ingest_catalog_codes.py --only broward  # refresh one, keep the rest

Sources (public pages only, no logins or cookies, >= 1.3 s between requests to a host):
  broward     catalog.broward.edu/course-descriptions/ (static CourseLeaf HTML per subject)
  valencia    catalog.valenciacollege.edu/coursedescriptions/coursesoffered/ (static CourseLeaf HTML)
  miami-dade  mdc.curricunet.com/catalog JSON page endpoints (the catalog app's own calls)
  santa-fe    catalog.sfcollege.edu Acalog course list, read in headless Chrome
  fscj        catalog.fscj.edu/courses (Coursedog), paged from inside headless Chrome
The two browser sources run through scripts/catalog_codes_browser.mjs.

A 403, captcha or challenge page is never worked around: the college is marked
'unavailable' (nothing read) or 'partial' (some subjects read) with the reason.
"""
from __future__ import annotations

import argparse
import datetime as dt
import html
import json
import re
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "courses" / "college-catalog-codes.json"
UA = "Mozilla/5.0 (compatible; transfer-pathway catalog-code index; public pages only)"
PAUSE = 1.3
CODE_RE = re.compile(r"^[A-Z]{3}\d{4}[A-Z]?$")
COLLEGES = ("broward", "valencia", "santa-fe", "fscj", "miami-dade")

_last_hit: dict[str, float] = {}


class Blocked(Exception):
    """The host answered with a 403/challenge; we stop instead of working around it."""


def fetch(url: str, headers: dict | None = None) -> str:
    host = urllib.parse.urlsplit(url).netloc
    wait = PAUSE - (time.monotonic() - _last_hit.get(host, 0))
    if wait > 0:
        time.sleep(wait)
    print(f"  GET {url}", file=sys.stderr, flush=True)
    req = urllib.request.Request(url, headers={"User-Agent": UA, **(headers or {})})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            body = r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        if e.code in (401, 403, 429, 503):
            raise Blocked(f"HTTP {e.code} from {url}") from e
        raise
    finally:
        _last_hit[host] = time.monotonic()
    low = body[:4000].lower()
    if "cf-challenge" in low or "challenges.cloudflare.com" in low or "captcha" in low:
        raise Blocked(f"challenge page from {url}")
    return body


def normalise(raw: list[str]) -> tuple[list[str], list[str]]:
    good, odd = set(), set()
    for r in raw:
        c = re.sub(r"\s+", "", html.unescape(r or "")).upper()
        (good if CODE_RE.match(c) else odd).add(c)
    return sorted(good), sorted(odd)


def courseleaf(index_url: str, link_re: str, code_re: str) -> dict:
    """Shared CourseLeaf walker: subject index page -> one page per subject prefix."""
    base = "{0.scheme}://{0.netloc}".format(urllib.parse.urlsplit(index_url))
    index = fetch(index_url)
    subjects = sorted(set(re.findall(link_re, index)))
    raw, failed = [], []
    for path in subjects:
        try:
            page = fetch(base + path)
        except (Blocked, urllib.error.URLError) as e:
            failed.append(f"{path} ({e})")
            if isinstance(e, Blocked):
                break
            continue
        raw += re.findall(code_re, page)
    return {"subjects": len(subjects), "failed": failed, "raw": raw, "edition": edition(index)}


def edition(text: str) -> str | None:
    m = re.search(r"(20\d\d)-(?:20)?(\d\d) (?:Edition|Catalog|College Catalog)", text)
    return f"{m.group(1)}-20{m.group(2)}" if m else None


def broward() -> dict:
    url = "https://catalog.broward.edu/course-descriptions/"
    r = courseleaf(url, r'href="(/course-descriptions/[a-z]+/)"', r'detail-code[^>]*>\s*([^<]+?)\s*<')
    return finish(url, r["raw"], r["subjects"], r["failed"], f"{r['edition'] or 'current'} catalog")


def valencia() -> dict:
    url = "https://catalog.valenciacollege.edu/coursedescriptions/coursesoffered/"
    r = courseleaf(url, r'href="(/coursedescriptions/coursesoffered/[a-z]+/)"',
                   r'courseblocktitle">\s*([A-Z]{3}(?:&#160;|\s)\d{4}[A-Z]?)')
    return finish(url, r["raw"], r["subjects"], r["failed"], f"{r['edition'] or 'current'} catalog")


def miami_dade() -> dict:
    root = "https://mdc.curricunet.com/catalog"
    hdr = {"X-Requested-With": "XMLHttpRequest", "Accept": "application/json"}
    cats = json.loads(fetch(f"{root}/_getCatalogs", hdr))
    active = [c for c in cats if c.get("StatusBaseId") == 1]
    if not active:
        raise Blocked("no active catalog listed by _getCatalogs")
    cat = active[0]
    cid = cat["Id"]
    top = json.loads(fetch(f"{root}/_getNavigation?id={cid}", hdr))["navs"]
    courses = next(n for n in top if (n.get("text") or "").strip().lower() == "courses")
    holders = json.loads(fetch(f"{root}/_getNavigation?id={cid}&parentId={courses['id']}", hdr))["navs"]
    subjects = []
    for h in holders:
        subjects += json.loads(fetch(f"{root}/_getNavigation?id={cid}&parentId={h['id']}", hdr))["navs"]
    raw, failed = [], []
    pair = re.compile(r'course-subject">\s*([A-Z]{3})\s*</span>\s*<span class="course-number">\s*(\d{4}[A-Z]?)\s*<')
    for s in subjects:
        try:
            page = json.loads(fetch(f"{root}/_getPage?catalogId={cid}&id={s['id']}", hdr))
        except Blocked as e:
            failed.append(f"{s.get('text')} ({e})")
            break
        for block in page.get("body", []):
            raw += [a + b for a, b in pair.findall(block.get("text") or "")]
    out = finish(f"{root}//iq/{courses['id']}", raw, len(subjects), failed, cat.get("Title") or "current catalog")
    out["note"] += (" Read from the catalog app's public JSON endpoints (_getCatalogs/_getNavigation/_getPage) over plain HTTPS;"
                    " the same host answered headless Chrome with 403, which was not pursued. Some listed entries carry a 'Historical'"
                    " course-record flag (e.g. ACG 2001) but are printed in the active 2026-2028 catalog, so they are kept.")
    return out


def browser(which: str) -> dict:
    proc = subprocess.run(["node", str(ROOT / "scripts" / "catalog_codes_browser.mjs"), which],
                          capture_output=True, text=True, timeout=1800)
    if proc.returncode != 0:
        raise RuntimeError(f"browser helper failed: {proc.stderr[-500:]}")
    d = json.loads(proc.stdout)
    good, odd = normalise(d["raw_codes"])
    complete = not d["errors"] and (d.get("expected_total") is None or len(d["raw_codes"]) == d["expected_total"])
    if which == "fscj":
        note = (f"Coursedog catalog search (active, shown-in-catalog filter of the catalog page itself), "
                f"{d['pages']} pages, {len(d['raw_codes'])}/{d['expected_total']} records; includes non-credit/adult-ed codes.")
    else:
        note = f"{d.get('catalog') or 'current catalog'}; Acalog course list (active only), {d['pages']} pages read in headless Chrome."
    return pack(d["source_url"], good, odd, complete, note, d["errors"])


def finish(source: str, raw: list[str], n_subjects: int, failed: list[str], label: str) -> dict:
    good, odd = normalise(raw)
    note = f"{label}; {n_subjects - len(failed)}/{n_subjects} subject pages read."
    return pack(source, good, odd, not failed and n_subjects > 0, note, failed)


def pack(source, good, odd, complete, note, problems) -> dict:
    if odd:
        note += f" {len(odd)} non-standard code(s) left out: {', '.join(odd[:8])}."
    if problems:
        note += " Missing: " + "; ".join(problems[:5])
    return {"status": "complete" if complete else ("partial" if good else "unavailable"),
            "source_url": source, "count": len(good), "note": note, "codes": good}


RUNNERS = {"broward": broward, "valencia": valencia, "miami-dade": miami_dade,
           "santa-fe": lambda: browser("santa-fe"), "fscj": lambda: browser("fscj")}
SOURCES = {"broward": "https://catalog.broward.edu/course-descriptions/",
           "valencia": "https://catalog.valenciacollege.edu/coursedescriptions/coursesoffered/",
           "miami-dade": "https://mdc.curricunet.com/catalog/",
           "santa-fe": "https://catalog.sfcollege.edu/content.php?catoid=28&navoid=857",
           "fscj": "https://catalog.fscj.edu/courses"}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--only", choices=COLLEGES, action="append")
    ap.add_argument("--out", type=Path, default=OUT)
    args = ap.parse_args()
    data = json.loads(args.out.read_text()) if args.only and args.out.exists() else {"colleges": {}}
    for college in args.only or COLLEGES:
        print(f"[{college}] fetching ...", file=sys.stderr)
        try:
            data["colleges"][college] = RUNNERS[college]()
        except (Blocked, urllib.error.URLError, RuntimeError, KeyError, StopIteration, ValueError) as e:
            data["colleges"][college] = {"status": "unavailable", "source_url": SOURCES[college], "count": 0,
                                         "note": f"Not read: {e}", "codes": []}
        c = data["colleges"][college]
        print(f"[{college}] {c['status']} {c['count']} codes", file=sys.stderr)
    data["observed_on"] = dt.date.today().isoformat()  # date the pages were read
    data["colleges"] = {k: data["colleges"][k] for k in COLLEGES if k in data["colleges"]}
    out = {"observed_on": data["observed_on"], "colleges": data["colleges"]}
    args.out.write_text(json.dumps(out, indent=1) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
