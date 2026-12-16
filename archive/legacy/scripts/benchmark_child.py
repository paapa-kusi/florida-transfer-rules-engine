"""Clean benchmark child. Before any measurement it imports only sys, time and resource, so interpreter and harness
modules cannot be mistaken for evaluator cost. Run as: python3 -I -B benchmark_child.py MODE ENGINE_DIR FACTS ITERATIONS.
MODE: cold (import, first and second call, with peak RSS at each point), warm_default or explicit (steady loop)."""
import resource
import sys
import time


def peak():
    value = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return value if sys.platform == "darwin" else value * 1024  # bytes on Darwin, kilobytes on Linux


def main(mode, engine, facts_path, iterations):
    before_modules = set(sys.modules)
    rss_start = peak()
    sys.path.insert(0, engine)
    t = time.perf_counter()
    import typed_policy as tp
    import_s = time.perf_counter() - t
    rss_import = peak()
    loaded = sorted(set(sys.modules) - before_modules)
    if not tp.__file__.startswith(engine):
        raise SystemExit("typed_policy was not loaded from the requested engine")
    with open(facts_path, encoding="utf-8") as handle:
        facts = tp.load_facts(handle.read())  # untimed, after import
    out = {"mode": mode, "peak_rss_start_bytes": rss_start, "peak_rss_after_import_bytes": rss_import,
           "import_s": import_s, "modules_loaded_by_import": len(loaded), "modules": loaded}
    if mode == "cold":
        t = time.perf_counter()
        tp.evaluate(facts[0])
        out["first_call_after_facts_s"] = time.perf_counter() - t
        out["peak_rss_after_first_call_bytes"] = peak()
        t = time.perf_counter()
        tp.evaluate(facts[0])
        out["second_call_s"] = time.perf_counter() - t
    else:
        registry = tp.default_registry() if mode == "explicit" else None
        if mode == "warm_default":
            tp.evaluate(facts[0])  # untimed warm-up
        t = time.perf_counter()
        for i in range(iterations):
            tp.evaluate(facts[i % len(facts)], registry)
        out["loop_s"] = time.perf_counter() - t
        out["per_call_us"] = out["loop_s"] / iterations * 1e6
    out["peak_rss_end_bytes"] = peak()
    import json  # only after every measurement
    print(json.dumps(out))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]))
