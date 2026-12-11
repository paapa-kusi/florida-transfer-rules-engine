"""Fixed benchmark protocol for the typed evaluator's public entry point. MEASURED on one machine, not a claim of generality.

Protocol (declared before the run; nothing is tuned on its output):
  * Two engines are exported from git objects (default: the baseline commit and HEAD) into private temp directories. Each holds only
    typed_policy.py and policy/florida-typed-clauses.json. This one harness file and one facts file are used for both.
  * Inputs: the 11 DEVELOPMENT fact records of docs/typed-fact-records-dev-2026-12-06.json, cycled for ITERATIONS public
    typed_policy.evaluate calls. These are not a fresh or held-out set and the decisions are not scored here.
  * Modes, each in its own fresh interpreter (python3 -I -B), one engine per process, old and new interleaved every trial:
      warm_default   evaluate(fact) with no registry. One untimed warm-up call first, so import and first parse are excluded.
      explicit       evaluate(fact, registry) with a registry built before timing (what the old default path would cost
                     if parsing were free). Separate from warm_default; the two are never mixed.
      cold           a new process times `import typed_policy` and the first evaluate(fact) separately.
      baseline_python  `python3 -I -B -c pass`: the interpreter floor for peak RSS and wall time.
  * Peak RSS is resource.getrusage(RUSAGE_SELF).ru_maxrss of the worker process: bytes on Darwin, kilobytes on Linux
    (normalised to bytes here). It is the process high-water mark, not a per-call figure.
  * Static size figures are exact counts from git objects. "Executable physical lines" are Python lines holding at
    least one token other than comment or blank, excluding docstring statements; JS counts non-blank lines outside
    // and /* */ comments. tests/ and generated showcase/data.js are excluded. These are counts, not quality.
Run: python3 -B scripts/benchmark_typed_policy.py [--old REF] [--new REF] [--trials N] [--iterations N] > out.json
"""
import argparse
import ast
import hashlib
import io
import json
import os
import platform
import resource
import statistics
import subprocess
import sys
import tempfile
import time
import tokenize
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FACTS = "docs/typed-fact-records-dev-2026-12-06.json"
ENGINE_FILES = ("typed_policy.py", "policy/florida-typed-clauses.json")
OLD_DEFAULT = "923dbf9d6e7f7806417b879b05b7a2f72a4f0977"
MODES = ("warm_default", "explicit", "cold")


def worker(mode, engine, facts_path, iterations):
    start = time.perf_counter()
    sys.path.insert(0, engine)
    import typed_policy as tp
    imported = time.perf_counter() - start
    if Path(tp.__file__).resolve().parent != Path(engine).resolve():
        raise SystemExit("typed_policy was not loaded from the requested engine")
    facts = tp.load_facts(Path(facts_path).read_text())
    result = {"facts": len(facts), "iterations": iterations, "mode": mode}
    if mode == "cold":
        t = time.perf_counter()
        tp.evaluate(facts[0])
        result.update(import_s=imported, first_call_s=time.perf_counter() - t)
    else:
        registry = tp.default_registry() if mode == "explicit" else None
        if mode == "warm_default":
            tp.evaluate(facts[0])  # untimed warm-up
        t = time.perf_counter()
        for i in range(iterations):
            tp.evaluate(facts[i % len(facts)], registry)
        elapsed = time.perf_counter() - t
        result.update(total_s=elapsed, per_call_us=elapsed / iterations * 1e6)
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    result["peak_rss_bytes"] = peak if sys.platform == "darwin" else peak * 1024
    print(json.dumps(result))


def export_engine(ref, directory):
    for name in ENGINE_FILES:
        target = Path(directory) / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(subprocess.run(["git", "show", f"{ref}:{name}"], capture_output=True, check=True, cwd=ROOT).stdout)


def run_worker(mode, engine, iterations):
    started = time.perf_counter()
    out = subprocess.run([sys.executable, "-I", "-B", str(Path(__file__).resolve()), "--worker", mode, "--engine", str(engine),
                          "--facts", str(ROOT / FACTS), "--iterations", str(iterations)],
                         capture_output=True, text=True, check=True, env={"PATH": os.environ.get("PATH", "")})
    row = json.loads(out.stdout)
    row["process_wall_s"] = time.perf_counter() - started
    return row


def baseline_python():
    started = time.perf_counter()
    code = ("import resource,sys;p=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss;"
            "print(p if sys.platform=='darwin' else p*1024)")
    out = subprocess.run([sys.executable, "-I", "-B", "-c", code], capture_output=True, text=True, check=True)
    return {"peak_rss_bytes": int(out.stdout), "process_wall_s": time.perf_counter() - started}


def summarise(values):
    return {"median": statistics.median(values), "min": min(values), "max": max(values), "n": len(values)}


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def tracked(ref):
    rows = subprocess.run(["git", "ls-tree", "-r", "-l", "--full-tree", ref], capture_output=True, text=True, check=True, cwd=ROOT).stdout
    files = {}
    for line in rows.splitlines():
        meta, path = line.split("\t", 1)
        files[path] = int(meta.split()[-1])
    return files


def blob(ref, path):
    return subprocess.run(["git", "show", f"{ref}:{path}"], capture_output=True, check=True, cwd=ROOT).stdout


def category(path):
    if path.startswith("tests/"):
        return "tests"
    if path == "showcase/data.js":
        return "generated_js"
    if path.endswith(".py") or path.startswith("showcase/") and path.endswith((".js", ".mjs", ".html", ".css")):
        return "code"
    if path.endswith(".md") or path.startswith(("docs/images/", "research_notes/", "reports/")) or path == ".omp/config.yml" or path.startswith(".omp/"):
        return "docs"
    return "data"


def python_executable_lines(source):
    tree = ast.parse(source)
    doc_lines = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)) and node.body:
            first = node.body[0]
            if isinstance(first, ast.Expr) and isinstance(getattr(first, "value", None), ast.Constant) and isinstance(first.value.value, str):
                doc_lines.update(range(first.lineno, first.end_lineno + 1))
    skip = {tokenize.COMMENT, tokenize.NL, tokenize.NEWLINE, tokenize.INDENT, tokenize.DEDENT, tokenize.ENDMARKER, tokenize.ENCODING}
    lines = set()
    for token in tokenize.generate_tokens(io.StringIO(source).readline):
        if token.type not in skip:
            lines.update(range(token.start[0], token.end[0] + 1))
    return len(lines - doc_lines)


def js_executable_lines(source):
    count, in_block = 0, False
    for raw in source.splitlines():
        line = raw.strip()
        if in_block:
            if "*/" in line:
                in_block, line = False, line.split("*/", 1)[1].strip()
            else:
                continue
        if line.startswith("/*"):
            in_block = "*/" not in line
            continue
        if line and not line.startswith("//"):
            count += 1
    return count


def static_metrics(ref):
    files = tracked(ref)
    sizes = {}
    for path, size in files.items():
        sizes[category(path)] = sizes.get(category(path), 0) + size
    executable = {"python": 0, "javascript": 0}
    for path in files:
        if category(path) != "code":
            continue
        if path.endswith(".py"):
            executable["python"] += python_executable_lines(blob(ref, path).decode())
        elif path.endswith((".js", ".mjs")):
            executable["javascript"] += js_executable_lines(blob(ref, path).decode())
    tests = 0
    for path in files:
        if path.startswith("tests/") and path.endswith(".py"):
            for node in ast.walk(ast.parse(blob(ref, path).decode())):
                if isinstance(node, ast.ClassDef):
                    tests += sum(isinstance(item, ast.FunctionDef) and item.name.startswith("test") for item in node.body)
    frozen = sum(size for path, size in files.items() if path.startswith(("docs/", "reports/", "research_notes/")))
    return {"ref": ref, "tracked_files": len(files), "logical_blob_bytes_total": sum(files.values()), "logical_blob_bytes_by_category": sizes,
            "executable_physical_lines": executable, "test_methods_by_ast": tests,
            "evidence_dir_bytes_docs_reports_notes": frozen}


def intentional_diffs(old_dir, new_dir):
    """Field-level JSON differences on the same 11 DEVELOPMENT facts, loaded through both engines in one process."""
    import importlib.util
    def load(name, directory):
        spec = importlib.util.spec_from_file_location(name, Path(directory) / "typed_policy.py")
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
        return module
    old, new = load("bench_old", old_dir), load("bench_new", new_dir)
    rows = json.loads((ROOT / FACTS).read_text())["facts"]
    differences = []
    for row in rows:
        a = old.evaluate(old.FactRecord.from_json(row)).to_json()
        b = new.evaluate(new.FactRecord.from_json(row)).to_json()
        if a != b:
            differences.append({"case_id": row["case_id"], "fields": {k: {"old": a[k], "new": b[k]} for k in a if a[k] != b[k]}})
    return {"facts": len(rows), "identical": len(rows) - len(differences), "differing": differences}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--worker")
    parser.add_argument("--engine")
    parser.add_argument("--facts")
    parser.add_argument("--old", default=OLD_DEFAULT)
    parser.add_argument("--new", default="HEAD")
    parser.add_argument("--trials", type=int, default=7)
    parser.add_argument("--iterations", type=int, default=1100)
    args = parser.parse_args()
    if args.worker:
        return worker(args.worker, args.engine, args.facts, args.iterations)
    if args.trials < 5:
        raise SystemExit("At least 5 trials are required by the protocol")
    refs = {name: subprocess.run(["git", "rev-parse", ref], capture_output=True, text=True, check=True, cwd=ROOT).stdout.strip()
            for name, ref in (("old", args.old), ("new", args.new))}
    with tempfile.TemporaryDirectory(prefix="typed-bench-") as base:
        dirs = {name: Path(base) / name for name in refs}
        for name, ref in refs.items():
            export_engine(ref, dirs[name])
        runs = {(name, mode): [] for name in refs for mode in MODES}
        floor = [baseline_python() for _ in range(args.trials)]
        for trial in range(args.trials):
            for mode in MODES:
                for name in (("old", "new") if trial % 2 == 0 else ("new", "old")):
                    runs[(name, mode)].append(run_worker(mode, dirs[name], args.iterations))
        results = {}
        for name in refs:
            results[name] = {
                "ref": refs[name], "evaluator_sha256": sha256(dirs[name] / "typed_policy.py"),
                "registry_sha256": sha256(dirs[name] / "policy/florida-typed-clauses.json"),
                "warm_default_per_call_us": summarise([r["per_call_us"] for r in runs[(name, "warm_default")]]),
                "warm_default_total_s": summarise([r["total_s"] for r in runs[(name, "warm_default")]]),
                "explicit_per_call_us": summarise([r["per_call_us"] for r in runs[(name, "explicit")]]),
                "explicit_total_s": summarise([r["total_s"] for r in runs[(name, "explicit")]]),
                "cold_import_s": summarise([r["import_s"] for r in runs[(name, "cold")]]),
                "cold_first_call_s": summarise([r["first_call_s"] for r in runs[(name, "cold")]]),
                "cold_process_wall_s": summarise([r["process_wall_s"] for r in runs[(name, "cold")]]),
                "peak_rss_bytes": {mode: summarise([r["peak_rss_bytes"] for r in runs[(name, mode)]]) for mode in MODES},
            }
        old_warm, new_warm = (results[n]["warm_default_total_s"]["median"] for n in ("old", "new"))
        old_explicit = results["old"]["explicit_total_s"]["median"]
        share = (old_warm - old_explicit) / old_warm
        report = {
            "label": "MEASURED on one machine, DEVELOPMENT inputs. A micro-benchmark of one public function; not a user-facing, accuracy or quality claim.",
            "environment": {"python": sys.version.split()[0], "implementation": platform.python_implementation(), "platform": platform.platform(),
                            "machine": platform.machine(), "ru_maxrss_unit": "bytes on Darwin, kilobytes*1024 on Linux"},
            "protocol": {"trials": args.trials, "iterations_per_trial": args.iterations, "facts_file": FACTS, "facts_sha256": sha256(ROOT / FACTS),
                         "harness_sha256": sha256(__file__), "harness_ran_from_working_tree": True,
                         "end_to_end_score_read": "NOT RUN (optional in the protocol)"},
            "engines": results,
            "python_floor": {"peak_rss_bytes": summarise([r["peak_rss_bytes"] for r in floor]), "process_wall_s": summarise([r["process_wall_s"] for r in floor])},
            "ratios_exact_from_medians": {
                "warm_default_old_over_new": old_warm / new_warm,
                "explicit_old_over_new": old_explicit / results["new"]["explicit_total_s"]["median"],
                "new_warm_default_over_old_explicit": new_warm / old_explicit,
                "cold_first_call_old_over_new": results["old"]["cold_first_call_s"]["median"] / results["new"]["cold_first_call_s"]["median"],
                "cold_import_old_over_new": results["old"]["cold_import_s"]["median"] / results["new"]["cold_import_s"]["median"],
                "peak_rss_warm_default_new_minus_old_bytes": results["new"]["peak_rss_bytes"]["warm_default"]["median"] - results["old"]["peak_rss_bytes"]["warm_default"]["median"],
            },
            "amdahl_ceiling": {
                "definition": "Share of the OLD warm default loop that explicit-registry evaluation does not pay, measured as (old warm - old explicit) / old warm. "
                              "Removing all of it cannot beat old_warm / old_explicit. Not a prediction for any other workload.",
                "removable_share": share, "ceiling_speedup": old_warm / old_explicit,
                "achieved_over_ceiling": (old_warm / new_warm) / (old_warm / old_explicit),
            },
            "static": {"old": static_metrics(refs["old"]), "new": static_metrics(refs["new"])},
            "intentional_json_diffs_on_the_11_dev_facts": intentional_diffs(dirs["old"], dirs["new"]),
        }
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
