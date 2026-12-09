"""Re-score the pinned eligible set after masking hyphenated codes and school names."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import re

import score


ELIGIBLE_SHA256 = "9130da2e00d171817574cbcc6bdf1a23fb6995de288b80692ebb6e12115e2edf"
CODE = re.compile(r"\b[A-Z]{3}[ \t–-]*[0-9]{4,5}[A-Z]?\b", re.I)
SCHOOL = re.compile(
    r"\b(?:Indian River State College|Hillsborough (?:Community )?College|IRSC|HCC)\b",
    re.I,
)


def masked_text(record):
    text = f"{record['title']}. {record['description']}"
    return CODE.sub("[COURSE]", SCHOOL.sub("[SCHOOL]", text))


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("author_checkout", type=Path)
    args = parser.parse_args()
    research_dir = args.author_checkout / "build" / "research"
    source = (research_dir / "scns-descriptor-audit" / "eligible.json").read_bytes()
    if sha256(source).hexdigest() != ELIGIBLE_SHA256:
        raise ValueError("Eligible set SHA-256 mismatch")
    data = json.loads(source)
    eligible = data["eligible"]
    keys = [(school, key) for school in ("IRSC", "HCC") for key in sorted(eligible[school])]
    texts = [masked_text(eligible[school][key]) for school, key in keys]
    score.MODEL = research_dir / "models" / "all-MiniLM-L6-v2"
    score.R.model_text = masked_text
    vectors = dict(zip(keys, score.Encoder().encode(texts), strict=True))
    index = {item: i for i, item in enumerate(keys)}
    bm25 = score.BM25Okapi([score.tokens(text) for text in texts])
    for source, target in (("IRSC", "HCC"), ("HCC", "IRSC")):
        rows = score.evaluate(
            (source, target), eligible, data["shared_identity_keys"], vectors, bm25, index
        )
        print(source, target, json.dumps(score.summarize(rows), sort_keys=True))


if __name__ == "__main__":
    main()
