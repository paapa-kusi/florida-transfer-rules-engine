"""Replay revealed historical fixtures and measure tracked product source."""
import argparse
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile

from benchmark_typed_policy import js_executable_lines, python_executable_lines

ROOT = Path(__file__).resolve().parents[1]
INDEX = ROOT / "archive/historical/index.json"
ENGINE = ("typed_policy.py", "policy/florida-typed-clauses.json")
OLD_ENGINE = "36b0e93e78d33787f131158659f68b8f29bb7cbf"
NEW_ENGINE = "8cda7b8828daf7e600d5c3ab89e305b9c1facc18"
REPLAY_SCRIPT = "scripts/replay_historical.py"
PLAN_FILES = ("archive/overnight/PLAN.md", "archive/overnight/RULINGS.md")
CODE_SUFFIXES = {".py", ".pyw", ".js", ".mjs", ".cjs", ".html", ".css", ".ts", ".tsx", ".jsx", ".sh"}
ENV = {
    **{key: value for key, value in os.environ.items() if not key.startswith("GIT_")},
    "GIT_NO_LAZY_FETCH": "1",
    "GIT_NO_REPLACE_OBJECTS": "1",
    "GIT_TERMINAL_PROMPT": "0",
    "GIT_OPTIONAL_LOCKS": "0",
    "LC_ALL": "C",
}


def run(argv, cwd=ROOT, env=ENV):
    result = subprocess.run(argv, cwd=cwd, env=env, capture_output=True)
    if result.returncode or result.stderr:
        message = result.stderr.decode(errors="replace").strip()
        raise RuntimeError(f"{' '.join(argv)} exited {result.returncode}: {message}")
    return result.stdout


def git(*args):
    return run(["git", *args])


def commit(ref):
    return git("rev-parse", "--verify", "--end-of-options", ref + "^{commit}").decode().strip()


def blob(ref, path):
    return git("cat-file", "blob", f"{ref}:{path}")


def snapshot(ref, root, paths=()):
    archive = git("archive", ref, "--", *paths)
    with tarfile.open(fileobj=io.BytesIO(archive)) as tree:
        tree.extractall(root, filter="data")


def report_path(name):
    return f"docs/{name}-2026-12-06.json"


def replay_jobs():
    fresh = "scripts/run_fresh_checklist_facts.py"
    yield ("29c712e5e4f420f0c911a41cbce6818850edb40a",
           ("scripts/run_typed_holdout.py", "--evaluate"),
           "florida-typed-holdout-predictions",
           (*ENGINE, "scripts/run_typed_holdout.py", report_path("florida-typed-holdout-facts")), None)
    for suffix, engine in (("old", OLD_ENGINE), ("new", NEW_ENGINE)):
        yield ("bc230ee67b407660fbd9fbd50965174f1ffbd18e",
               (fresh, "--engine-root", "engine", "--revision", engine),
               f"florida-checklist-fresh-predictions-{suffix}",
               (fresh, report_path("florida-checklist-fresh-facts")), engine)
    yield (NEW_ENGINE, ("scripts/historical_cutoff_dev.py",),
           "historical-cutoff-checklist-dev", ("scripts/historical_cutoff_dev.py", *ENGINE), None)
    yield (OLD_ENGINE, ("scripts/typed_policy_compare.py",), "typed-policy-dev-comparison", (), None)
    yield ("9aca5ffb1f73a896cd0b04aa6ba738bbcbd66415", ("scripts/florida_blind_results.py",),
           "florida-results-comparison", (), None)
    yield ("8541833e844d6ad90eefd229f9d1097b1f1a680d", ("scripts/score_typed_holdout.py",),
           "florida-typed-holdout-score", (), None)
    yield ("923dbf9d6e7f7806417b879b05b7a2f72a4f0977", ("scripts/score_fresh_checklist.py",),
           "florida-checklist-fresh-score", (), None)


def verify_frozen(ref, index, include_worktree):
    entries = set(git("ls-tree", "-r", "--name-only", "-z", ref, "--",
                      *index["sha256"]).decode().split("\0"))
    errors = []
    for path, digest in index["sha256"].items():
        if path not in entries:
            errors.append(f"missing at {ref}: {path}")
        elif sha256(blob(ref, path)).hexdigest() != digest:
            errors.append(f"changed at {ref}: {path}")
        if include_worktree:
            file = ROOT / path
            if not file.is_file() or file.is_symlink():
                errors.append(f"missing or replaced in worktree: {path}")
            elif sha256(file.read_bytes()).hexdigest() != digest:
                errors.append(f"changed in worktree: {path}")
    if errors:
        raise RuntimeError("\n".join(errors))


def replay(index):
    git_dir = git("rev-parse", "--absolute-git-dir").decode().strip()
    receipts = {}
    for ref, argv, name, paths, engine in replay_jobs():
        path = report_path(name)
        expected = blob(index["baseline"], path)
        first = None
        for attempt in (1, 2):
            with tempfile.TemporaryDirectory(prefix="transfer-replay-") as directory:
                scratch = Path(directory)
                root = scratch / "tree"
                snapshot(ref, root, paths)
                if engine:
                    snapshot(engine, root / "engine", ENGINE)
                env = {**ENV, "GIT_DIR": git_dir, "GIT_WORK_TREE": str(root), "TMPDIR": directory}
                actual = run([sys.executable, "-E", "-s", "-B", "-X", "utf8", *argv], root, env)
            if actual != expected or (first is not None and actual != first):
                raise RuntimeError(f"{path}, pass {attempt}, pin {ref}: "
                                   f"expected {sha256(expected).hexdigest()}, got {sha256(actual).hexdigest()}")
            first = actual
        receipts[path] = {"snapshot": ref, "engine_snapshot": engine, "passes": 2,
                          "bytes": len(first), "sha256": sha256(first).hexdigest()}
    return receipts


def category(path, replay_only):
    if path.startswith("tests/") or path == "showcase/test.mjs":
        return "tests"
    if path in replay_only:
        return "archive"
    if path == "showcase/data.js":
        return "generated"
    if path.startswith("policy/") and Path(path).suffix not in CODE_SUFFIXES:
        return "policy"
    if Path(path).suffix in CODE_SUFFIXES:
        return "product"
    if path.startswith("archive/"):
        return "archive"
    if path.startswith((".omp/", "docs/", "reports/", "research_notes/")) or path.endswith(".md"):
        return "docs"
    if path.startswith(".github/workflows/"):
        return "workflows"
    return "other"


def inventory(ref, replay_only):
    # Do not traverse the overnight fixture lane. Only the explicitly named plan files enter scope.
    roots = git("ls-tree", "--name-only", "-z", ref).decode().rstrip("\0").split("\0")
    archive_roots = git("ls-tree", "--name-only", "-z", ref, "--", "archive")
    paths = [name for name in roots if name != "archive"]
    if archive_roots:
        children = git("ls-tree", "--name-only", "-z", f"{ref}:archive").decode().rstrip("\0").split("\0")
        paths.extend(f"archive/{name}" for name in children if name != "overnight")
        paths.extend(PLAN_FILES)
    paths = git("ls-tree", "-r", "--name-only", "-z", ref, "--", *paths).decode().rstrip("\0").split("\0")
    totals = {group: dict(files=0, lf_lines=0, bytes=0) for group in
              ("product", "policy", "tests", "docs", "generated", "archive", "workflows", "other")}
    executable = {"python": 0, "javascript": 0}
    files = {}
    for path in paths:
        source = blob(ref, path)
        group = category(path, replay_only)
        try:
            source_text = source.decode("utf-8")
        except UnicodeDecodeError:
            source_text = None
        lines = source_text.count("\n") if source_text is not None else 0
        files[path] = {"category": group, "lf_lines": lines, "bytes": len(source)}
        totals[group]["files"] += 1
        totals[group]["lf_lines"] += lines
        totals[group]["bytes"] += len(source)
        if group == "product" and path.endswith((".py", ".pyw")):
            executable["python"] += python_executable_lines(source.decode("utf-8"))
        if group == "product" and path.endswith((".js", ".mjs", ".cjs")):
            executable["javascript"] += js_executable_lines(source.decode("utf-8"))
    return {"revision": ref, "totals": totals, "executable_lines": executable, "files": files}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate", help="Committed revision to check. Defaults to HEAD plus worktree preservation.")
    parser.add_argument("--inventory-only", action="store_true", help="Measure without executing fixture replays.")
    args = parser.parse_args()
    index = json.loads(INDEX.read_text())
    baseline, candidate = commit(index["baseline"]), commit(args.candidate or "HEAD")
    verify_frozen(baseline, index, False)
    verify_frozen(candidate, index, args.candidate is None)
    archived = {path for path in index["sha256"] if path.startswith("scripts/")} | {REPLAY_SCRIPT}
    compare = {name: inventory(ref, archived) for name, ref in
               (("baseline", baseline), ("candidate", candidate))}
    before, after = (compare[name]["totals"] for name in ("baseline", "candidate"))
    report = {
        **compare,
        "protected_paths": len(index["sha256"]),
        "missing_or_changed_paths": [],
        "delta": {group: {key: after[group][key] - count for key, count in totals.items()}
                  for group, totals in before.items()},
        "product_plus_policy_bytes_delta": sum(after[group]["bytes"] - before[group]["bytes"]
                                               for group in ("product", "policy")),
        "product_executable_lines_delta": {
            language: compare["candidate"]["executable_lines"][language] - count
            for language, count in compare["baseline"]["executable_lines"].items()
        },
    }
    if not args.inventory_only:
        report["replays"] = replay(index)
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    try:
        main()
    except (RuntimeError, OSError, tarfile.TarError) as error:
        raise SystemExit(f"Historical replay failed: {error}") from None
