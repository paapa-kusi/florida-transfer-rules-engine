"""Verify the freeze's public metadata and fact structure without reading gold."""

from collections import Counter
import hashlib
import json
from pathlib import Path
import subprocess
import sys


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def main():
    manifest_path = Path(sys.argv[1])
    raw = manifest_path.read_bytes()
    if digest(raw) != sys.argv[2]:
        raise ValueError("manifest digest mismatch")
    manifest = json.loads(raw)
    registry = subprocess.check_output([
        "git", "--no-replace-objects", "show",
        f"{manifest['baseline_revision']}:policy/florida-typed-clauses.json",
    ])
    if digest(registry) != manifest["registry_sha256"]:
        raise ValueError("registry digest mismatch")
    union = set()
    for split, expected in sorted(manifest["splits"].items()):
        facts = (manifest_path.parent / split / "facts.json").read_bytes()
        if digest(facts) != expected["facts_sha256"]:
            raise ValueError(f"{split} fact digest mismatch")
        rows = json.loads(facts)["rows"]
        identifiers = {row["case_id"] for row in rows}
        prefix = f"FTRE-{split[0].upper()}"
        families = Counter(row["case_id"].split("-")[1] for row in rows)
        if (len(rows) != expected["cases"] or len(identifiers) != len(rows)
                or len(families) != expected["families"]
                or set(families.values()) != {6} or not all(item.startswith(prefix) for item in identifiers)):
            raise ValueError(f"{split} counts or identities differ")
        normalized = [json.dumps(
            {key: value for key, value in row.items() if key not in ("case_id", "unmodeled_facts")},
            sort_keys=True, separators=(",", ":"), allow_nan=False,
        ) for row in rows]
        if len(set(normalized)) != len(rows) or union.intersection(normalized):
            raise ValueError("duplicate nonincidental fact signatures")
        union.update(normalized)
        print(f"{split}: {len(rows)} verified inputs across {len(families)} families")
    print("Registry, manifest, counts and distinct fact signatures verified without reading gold.")


if __name__ == "__main__":
    main()
