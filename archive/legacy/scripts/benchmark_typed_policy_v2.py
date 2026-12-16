"""Corrected paired benchmark. Supersedes the cold and RSS reading of scripts/benchmark_typed_policy.py, whose worker
imported argparse, subprocess, json and more before it measured; that artifact is kept unchanged as history.

Per trial and per engine (old and new interleaved, alternating order), each in a fresh `python3 -I -B` child
(scripts/benchmark_child.py, which imports only sys/time/resource before measuring):
  cold          import time, first call after facts load, second call, peak RSS at start, after import, after first call
  warm_default  steady loop of public evaluate(fact), no registry, one untimed warm-up
  explicit      steady loop with a registry built before timing
  `python3 -I -B -c pass`  interpreter floor.
Optional --end-to-end runs the whole scripts/typed_policy_compare.py report flow from a git-exported tree of each ref and
compares the output bytes, to see what whole-process time and output do. Both refs run their own committed copy of that script.
MEASURED on one machine; DEVELOPMENT inputs; descriptive only.
Run: python3 -B scripts/benchmark_typed_policy_v2.py --old REF --new REF [--trials 7] [--iterations 1100] [--end-to-end] > out.json
"""
import argparse
import hashlib
import json
import os
import platform
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import benchmark_typed_policy as v1  # static counting helpers only; its worker and driver are not used

FACTS = v1.FACTS
CHILD = Path(__file__).resolve().parent / "benchmark_child.py"
ENV = {"PATH": os.environ.get("PATH", "")}


def child(mode, engine, iterations):
    return json.loads(subprocess.run([sys.executable, "-I", "-B", str(CHILD), mode, str(engine), str(ROOT / FACTS), str(iterations)],
                                     capture_output=True, text=True, check=True, env=ENV).stdout)


def floor():
    code = "import resource,sys;p=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss;print(p if sys.platform=='darwin' else p*1024)"
    t = time.perf_counter()
    rss = int(subprocess.run([sys.executable, "-I", "-B", "-c", code], capture_output=True, text=True, check=True, env=ENV).stdout)
    return {"peak_rss_bytes": rss, "wall_s": time.perf_counter() - t}


def stats(values):
    return {"median": statistics.median(values), "min": min(values), "max": max(values), "n": len(values)}


def export_tree(ref, directory):
    archive = subprocess.run(["git", "archive", ref], capture_output=True, check=True, cwd=ROOT).stdout
    subprocess.run(["tar", "-x", "-C", str(directory)], input=archive, check=True)


def end_to_end(tree):
    t = time.perf_counter()
    out = subprocess.run([sys.executable, "-B", "scripts/typed_policy_compare.py"], capture_output=True, check=True, cwd=tree, env=ENV)
    return time.perf_counter() - t, out.stdout


def engine_only(ref):
    sizes = {name: len(v1.blob(ref, name)) for name in v1.ENGINE_FILES}
    return {"files": sizes, "total_bytes": sum(sizes.values()),
            "executable_lines_typed_policy_py": v1.python_executable_lines(v1.blob(ref, "typed_policy.py").decode())}


def per_file_lines(ref):
    rows = {}
    for path in v1.tracked(ref):
        if v1.category(path) == "code" and path.endswith(".py"):
            rows[path] = v1.python_executable_lines(v1.blob(ref, path).decode())
    return rows


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--old", required=True)
    parser.add_argument("--new", required=True)
    parser.add_argument("--trials", type=int, default=7)
    parser.add_argument("--iterations", type=int, default=1100)
    parser.add_argument("--end-to-end", action="store_true")
    args = parser.parse_args()
    if args.trials < 5:
        raise SystemExit("At least 5 trials are required by the protocol")
    refs = {n: subprocess.run(["git", "rev-parse", r], capture_output=True, text=True, check=True, cwd=ROOT).stdout.strip()
            for n, r in (("old", args.old), ("new", args.new))}
    with tempfile.TemporaryDirectory(prefix="typed-bench2-") as base:
        trees = {}
        for name, ref in refs.items():
            trees[name] = Path(base) / name
            trees[name].mkdir()
            if args.end_to_end:
                export_tree(ref, trees[name])
            else:
                v1.export_engine(ref, trees[name])
        runs = {(n, m): [] for n in refs for m in ("cold", "warm_default", "explicit")}
        floors = [floor() for _ in range(args.trials)]
        e2e = {n: [] for n in refs}
        e2e_bytes = {}
        for trial in range(args.trials):
            order = ("old", "new") if trial % 2 == 0 else ("new", "old")
            for mode in ("cold", "warm_default", "explicit"):
                for name in order:
                    runs[(name, mode)].append(child(mode, trees[name], args.iterations))
            if args.end_to_end:
                for name in order:
                    seconds, data = end_to_end(trees[name])
                    e2e[name].append(seconds)
                    e2e_bytes[name] = data
        engines = {}
        for name in refs:
            cold, warm, expl = (runs[(name, m)] for m in ("cold", "warm_default", "explicit"))
            engines[name] = {
                "ref": refs[name],
                "evaluator_sha256": v1.sha256(trees[name] / "typed_policy.py"),
                "registry_sha256": v1.sha256(trees[name] / "policy/florida-typed-clauses.json"),
                "cold": {
                    "import_s": stats([r["import_s"] for r in cold]),
                    "first_call_after_facts_s": stats([r["first_call_after_facts_s"] for r in cold]),
                    "second_call_s": stats([r["second_call_s"] for r in cold]),
                    "peak_rss_start_bytes": stats([r["peak_rss_start_bytes"] for r in cold]),
                    "peak_rss_after_import_bytes": stats([r["peak_rss_after_import_bytes"] for r in cold]),
                    "peak_rss_after_first_call_bytes": stats([r["peak_rss_after_first_call_bytes"] for r in cold]),
                    "modules_loaded_by_import": sorted({r["modules_loaded_by_import"] for r in cold}),
                    "modules_in_import_set": cold[0]["modules"],
                },
                "warm_default": {"loop_s": stats([r["loop_s"] for r in warm]), "per_call_us": stats([r["per_call_us"] for r in warm]),
                                 "peak_rss_end_bytes": stats([r["peak_rss_end_bytes"] for r in warm])},
                "explicit": {"loop_s": stats([r["loop_s"] for r in expl]), "per_call_us": stats([r["per_call_us"] for r in expl]),
                             "peak_rss_end_bytes": stats([r["peak_rss_end_bytes"] for r in expl])},
                "engine_only": engine_only(refs[name]),
            }
        med = lambda n, *path: _dig(engines[n], path)["median"]
        ratios = {
            "warm_default_old_over_new": med("old", "warm_default", "loop_s") / med("new", "warm_default", "loop_s"),
            "explicit_old_over_new": med("old", "explicit", "loop_s") / med("new", "explicit", "loop_s"),
            "cold_import_old_over_new": med("old", "cold", "import_s") / med("new", "cold", "import_s"),
            "first_call_after_facts_old_over_new": med("old", "cold", "first_call_after_facts_s") / med("new", "cold", "first_call_after_facts_s"),
            "second_call_old_over_new": med("old", "cold", "second_call_s") / med("new", "cold", "second_call_s"),
            "new_warm_default_over_old_explicit": med("new", "warm_default", "loop_s") / med("old", "explicit", "loop_s"),
        }
        old_warm, old_explicit = med("old", "warm_default", "loop_s"), med("old", "explicit", "loop_s")
        report = {
            "label": "MEASURED on one machine, DEVELOPMENT inputs, descriptive only. Corrects the cold and RSS reading of docs/typed-policy-benchmark-2026-12-06.json (kept as history).",
            "environment": {"python": sys.version.split()[0], "implementation": platform.python_implementation(), "platform": platform.platform(),
                            "machine": platform.machine(), "ru_maxrss_unit": "bytes on Darwin, kilobytes*1024 on Linux"},
            "protocol": {"trials": args.trials, "iterations_per_trial": args.iterations, "facts_file": FACTS, "facts_sha256": v1.sha256(ROOT / FACTS),
                         "harness_sha256": v1.sha256(__file__), "child_sha256": v1.sha256(CHILD),
                         "child_imports_before_measurement": ["sys", "time", "resource"], "end_to_end": args.end_to_end,
                         "rss_note": "ru_maxrss is a process high-water mark sampled at the named points; start is the interpreter plus sys/time/resource."},
            "python_floor": {"peak_rss_bytes": stats([f["peak_rss_bytes"] for f in floors]), "wall_s": stats([f["wall_s"] for f in floors])},
            "engines": engines, "ratios_exact_from_medians": ratios,
            "amdahl_ceiling": {"removable_share": (old_warm - old_explicit) / old_warm, "ceiling_speedup": old_warm / old_explicit,
                               "achieved_over_ceiling": ratios["warm_default_old_over_new"] / (old_warm / old_explicit),
                               "definition": "ceiling if the per-call registry cost were zero, from the old engine's own loops"},
            "static": {"old_per_file_executable_python_lines": per_file_lines(refs["old"]), "new_per_file_executable_python_lines": per_file_lines(refs["new"]),
                       "old": v1.static_metrics(refs["old"]), "new": v1.static_metrics(refs["new"])},
        }
        if args.end_to_end:
            report["end_to_end_report_flow"] = {
                "command": "python3 -B scripts/typed_policy_compare.py, run from a git-exported tree of each ref",
                "wall_s": {n: stats(e2e[n]) for n in refs}, "ratio_old_over_new": statistics.median(e2e["old"]) / statistics.median(e2e["new"]),
                "output_sha256": {n: hashlib.sha256(e2e_bytes[n]).hexdigest() for n in refs},
                "output_bytes_identical": e2e_bytes["old"] == e2e_bytes["new"],
                "output_identical_after_masking_evaluator_hashes": _mask(e2e_bytes["old"]) == _mask(e2e_bytes["new"]),
            }
    print(json.dumps(report, indent=2, sort_keys=True))


def _dig(data, path):
    for key in path:
        data = data[key]
    return data


def _mask(data):
    rows = json.loads(data)
    for key in ("policy/florida-typed-clauses.json", "typed_policy.py"):
        for holder in _find(rows, key):
            holder[key] = "<masked>"
    return json.dumps(rows, sort_keys=True)


def _find(node, key):
    if isinstance(node, dict):
        if key in node:
            yield node
        for value in node.values():
            yield from _find(value, key)
    elif isinstance(node, list):
        for value in node:
            yield from _find(value, key)


if __name__ == "__main__":
    main()
