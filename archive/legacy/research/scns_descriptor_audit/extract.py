"""Extract IRSC/HCC course records from pinned local PDFs (read-only source checkout).

Writes raw prose only to build/research/scns-descriptor-audit/ (gitignored).
Usage: .venv/bin/python -I research/scns_descriptor_audit/extract.py <scns-candidate-sources dir>
"""
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import sys

import fitz

sys.path.insert(0, str(Path(__file__).resolve().parent))
import records as R  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "build" / "research" / "scns-descriptor-audit"
SOURCES = {
    "IRSC": ("irsc-2024-25.pdf", "94743aea60e122526090c461f435764e870ff7dc8c6b84977d29952b95b83233", 177, 294),
    "HCC": ("hcc-2024-25.pdf", "0ccdcfb141ebcdcc931c188d7ad6f05faea9b7e0e61a07fdd54b2721b724bc9f", 206, 329),
}


def extract(institution, source_dir):
    name, digest, first, last = SOURCES[institution]
    path = Path(source_dir) / name
    assert sha256(path.read_bytes()).hexdigest() == digest, f"{name} digest mismatch"
    document = fitz.open(path)
    # Concatenate pages with offsets so records can cross page boundaries.
    parts, offsets, cursor = [], [], 0
    for page_number in range(first, last + 1):
        text = R.normalize(document[page_number - 1].get_text()) + "\n"
        offsets.append((cursor, page_number))
        parts.append(text)
        cursor += len(text)
    corpus = "".join(parts)

    def page_of(position):
        page = first
        for start, number in offsets:
            if start > position:
                break
            page = number
        return page

    matches = list(R.HEADING[institution].finditer(corpus))
    boundaries = sorted({m.start() for m in R.BOUNDARY[institution].finditer(corpus)} | {m.start() for m in matches})
    rows = []
    for match in matches:
        end = next((b for b in boundaries if b >= match.end()), len(corpus))
        body = R.clean_body(institution, corpus[match.end():end])
        title = " ".join(match["title"].split())
        flags = match.groupdict().get("flags") or ""
        rows.append({
            "institution": institution, "page": page_of(match.start()),
            "end_page": page_of(max(match.start(), end - 1)),
            "prefix": match["prefix"], "number": match["number"], "suffix": match["suffix"],
            "code": f"{match['prefix']}{match['number']}{match['suffix']}",
            "title": title, "units": " ".join(match["units"].split()), "unit_kind": match["unit_kind"],
            "non_transfer": "(N)" in flags or "(N)" in title,
            "description": body,
        })
    return rows


def main(source_dir):
    OUT.mkdir(parents=True, exist_ok=True)
    summary, eligible = {}, {}
    for institution in SOURCES:
        rows = extract(institution, source_dir)
        reasons = Counter()
        keyed = defaultdict(list)
        for row in rows:
            row["exclusion"] = R.exclusion_reason(row)
            reasons[row["exclusion"] or "eligible"] += 1
            if row["exclusion"] is None:
                keyed[R.identity_key(row["prefix"], row["number"], row["suffix"])].append(row)
        duplicates = {key for key, group in keyed.items() if len(group) > 1}
        for key in duplicates:
            for row in keyed[key]:
                row["exclusion"] = "duplicate_identity_within_institution"
        reasons["duplicate_identity_within_institution"] = sum(len(keyed[k]) for k in duplicates)
        reasons["eligible"] -= reasons["duplicate_identity_within_institution"]
        eligible[institution] = {"|".join(key): group[0] for key, group in keyed.items() if key not in duplicates}
        summary[institution] = {"headings": len(rows), "outcomes": dict(sorted(reasons.items()))}
        (OUT / f"{institution.lower()}-records.json").write_text(json.dumps(rows, indent=1, ensure_ascii=False))
    shared = sorted(set(eligible["IRSC"]) & set(eligible["HCC"]))
    payload = json.dumps({"eligible": eligible, "shared_identity_keys": shared}, indent=1,
                         ensure_ascii=False, sort_keys=True).encode()
    (OUT / "eligible.json").write_bytes(payload)
    summary["shared_identity_keys"] = len(shared)
    summary["eligible_sha256"] = sha256(payload).hexdigest()
    (OUT / "extraction-summary.json").write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main(sys.argv[1])
