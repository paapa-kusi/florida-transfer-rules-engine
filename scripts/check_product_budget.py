"""Measure active product size and function complexity against the original brief."""

import argparse
import ast
import csv
import io
import json
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
INVENTORY = "docs/engineering/pinned-inventory.json"
MAX_CC = 10


def run(*argv):
    return subprocess.check_output(argv, cwd=ROOT)


def product_paths():
    coverage = ast.parse((ROOT / ".github/ci/coverage.py").read_bytes())
    python_paths = next(
        ast.literal_eval(node.value)
        for node in coverage.body
        if isinstance(node, ast.Assign)
        and any(isinstance(target, ast.Name) and target.id == "PRODUCT_PATHS" for target in node.targets)
    )
    package = (ROOT / ".github/ci/package_pages.sh").read_text()
    assets = package.split("assets=(\n", 1)[1].split("\n)", 1)[0].split()
    generated = {"data.js", "audit-data.js"}
    return sorted(set(python_paths) | {path for path in assets if Path(path).name not in generated})


def size(blobs):
    return {"files": len(blobs), "physical_lines": sum(len(blob.splitlines()) for blob in blobs),
            "bytes": sum(map(len, blobs))}


def baseline():
    inventory = json.loads((ROOT / INVENTORY).read_bytes())
    revision = inventory["revision"]
    paths = sorted(path for path, category in inventory["categories"].items() if category == "product")
    return {"revision": revision, **size([run("git", "--no-replace-objects", "show", f"{revision}:{path}")
                                         for path in paths])}


def radon_functions(items):
    for item in items:
        if item["type"] in {"function", "method"}:
            yield item["name"], item["lineno"], item["complexity"]
        for key in ("closures", "methods", "inner_classes"):
            yield from radon_functions(item.get(key, []))


def python_scores(paths, offline):
    blocks = json.loads(run("uvx", *offline, "radon==6.0.1", "cc", "-j", "--show-closures", *paths))
    return {(path, name, line, cc) for path, items in blocks.items() for name, line, cc in radon_functions(items)}


def javascript_scores(paths, offline):
    output = run("uvx", *offline, "lizard==1.17.31", "-l", "javascript", "--csv", *paths)
    return [(row[6], row[7], int(row[9]), int(row[1])) for row in csv.reader(io.StringIO(output.decode()))]


def complexity(paths, offline):
    measures = {}
    for suffix, scan in ((".py", python_scores), (".js", javascript_scores)):
        scores = scan([path for path in paths if path.endswith(suffix)], offline)
        measures[suffix] = {
            "functions": len(scores),
            "max_cc": max(row[-1] for row in scores),
            "over_cap": sorted(row for row in scores if row[-1] > MAX_CC),
        }
    return measures


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--offline", action="store_true", help="use cached uv tools without network access")
    args = parser.parse_args()
    paths = product_paths()
    original = baseline()
    current = size([(ROOT / path).read_bytes() for path in paths])
    cc = complexity(paths, ("--offline",) if args.offline else ())
    print(json.dumps({"baseline": original, "product": current, "complexity": cc, "paths": paths}, indent=2))
    return int(current["physical_lines"] >= original["physical_lines"]
               or any(group["over_cap"] for group in cc.values()))


if __name__ == "__main__":
    raise SystemExit(main())
