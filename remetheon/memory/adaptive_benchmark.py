"""Deterministic adaptive routing controls; optional end-to-end timing."""
import argparse
import json
from pathlib import Path
from time import perf_counter
from hashlib import sha256

from remetheon.memory.knowledge import Knowledge
from remetheon.memory.adaptive_discovery import AdaptiveDiscovery
from remetheon.memory.abstraction_benchmark import eq, problem
from remetheon.memory.discovery_benchmark import oracle, _check_result


def corpus():
    training = [problem("one", [eq("ab",0),eq("bc",0)], eq("ac",0)),
                problem("two", [eq("ac",0),eq("cd",0)], eq("ad",0))]
    tests = [("exact-cache", training[0]),
             ("exact-plan", problem("exact", [eq("ab",0),eq("bc",0),eq("cd",0)], eq("ad",0))),
             ("renamed-plan", problem("renamed", [eq("wx",0),eq("xy",0),eq("yz",0)], eq("wz",0))),
             ("renamed-plan", problem("renamed-two", [eq("pq",0),eq("qr",0),eq("rs",0)], eq("ps",0))),
             ("cold", problem("opposite", [eq("wx",0),eq("xy",0),eq("yz",0)], eq("wz",1))),
             ("cold", problem("missing", [eq("wx",0),eq("yz",0)], eq("wz",0))),
             ("cold", problem("conflict", [eq("wx",0),eq("xy",0),eq("yz",0),eq("wx",1)], eq("wz",0)))]
    return training, tests


def run(*, timing=False):
    training, tests = corpus()
    k = Knowledge(":memory:")
    engine = AdaptiveDiscovery(k)
    records = []
    try:
        for p in training:
            if not k.prove_xor(p)["lemma_id"]:
                raise RuntimeError("training failed")
        before = k.memory.export()
        for expected_route, p in tests:
            start = perf_counter()
            cold = k.prove_xor(p, reuse=False)
            baseline_seconds = perf_counter() - start
            start = perf_counter()
            result = engine.prove(p)
            adaptive_seconds = perf_counter() - start
            expected = oracle(p)
            if any(r["status"] != expected or not _check_result(p, r) for r in (cold, result)):
                raise RuntimeError("oracle or evidence mismatch: " + p["id"])
            if result["mode"] != expected_route:
                raise RuntimeError("designed route control failed: " + p["id"])
            row = {"problem": p, "expected_route": expected_route, "expected": expected,
                   "baseline": cold, "adaptive": result}
            if timing:
                row["seconds"] = {"baseline": baseline_seconds, "adaptive": adaptive_seconds}
            records.append(row)
        if before != k.memory.export():
            raise RuntimeError("evaluation mutated training memory")
        return {"schema_version": 1, "training": training, "training_memory": before,
                "corpus_sha256": sha256(json.dumps([training, tests], sort_keys=True).encode()).hexdigest(),
                "results": records, "feedback": engine.feedback,
                "summary": {"cases": len(records),
                            "baseline_search_calls": sum(r["baseline"]["search_calls"] for r in records),
                            "adaptive_search_calls": sum(r["adaptive"]["search_calls"] for r in records)},
                "all_results_oracle_checked": True,
                "scope": "designed finite GF(2) routing controls; exact cache case intentionally repeated",
                "metric_limits": "optional wall times are single-run end-to-end route observations, excluding training; no speedup inference"}
    finally:
        k.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--timing", action="store_true")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    output = json.dumps(run(timing=args.timing), indent=2, sort_keys=True) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(output, encoding="utf-8")
    else:
        print(output, end="")


if __name__ == "__main__":
    main()
