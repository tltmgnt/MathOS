"""Paired synthetic recursive optimization controls, not a research holdout."""
import argparse
import json
from hashlib import sha256
from pathlib import Path

from remetheon.memory.knowledge import Knowledge
from remetheon.memory.abstraction_benchmark import eq, problem
from remetheon.memory.adaptive_discovery import AdaptiveDiscovery
from remetheon.memory.discovery_benchmark import oracle, _check_result
from remetheon.memory.recursive_optimization import RecursiveOptimizer


def run():
    training = [problem("source", [eq("abc", 1), eq("c", 0)], eq("ab", 1)),
                problem("renamed-source", [eq("xyz", 1), eq("z", 0)], eq("xy", 1))]
    axioms = [eq("a", 1), eq("bc", 0), eq("c", 0)]
    cases = [
        ("warmup", problem("first", axioms, eq("ab", 1))),
        ("same-context-permutation", problem("second", list(reversed(axioms)), eq("ab", 1))),
        ("opposite", problem("opposite", axioms, eq("ab", 0))),
        ("missing", problem("missing", axioms[::2], eq("ab", 1))),
        ("inconsistent", problem("conflict", axioms + [eq("a", 0)], eq("ab", 1))),
    ]
    k = Knowledge(":memory:")
    try:
        for p in training:
            if not k.prove_xor(p)["lemma_id"]:
                raise RuntimeError("training admission failed")
        frozen = k.memory.export()
        baseline = AdaptiveDiscovery(k)
        optimized = RecursiveOptimizer(k)
        evidence = []
        for family, p in cases:
            a = baseline.prove(p, topology=True)
            b = optimized.prove(p)
            expected = oracle(p)
            if any(r["status"] != expected or not _check_result(p, r) for r in (a, b)):
                raise RuntimeError("oracle or replay disagreement: " + p["id"])
            evidence.append({"family": family, "problem": p, "expected": expected,
                             "baseline": a, "optimized": b})
        if k.memory.export() != frozen:
            raise RuntimeError("evaluation mutated verified memory")
        if any(e["optimized"]["mode"] != "gap-plan" for e in evidence[:2]):
            raise RuntimeError("designed bridge control failed")
        if len(evidence[0]["optimized"]["route_attempts"]) != 3 or len(evidence[1]["optimized"]["route_attempts"]) != 1:
            raise RuntimeError("feedback ordering control failed")
        return {"schema_version": 1, "training": training, "training_memory": frozen,
                "corpus_sha256": sha256(json.dumps([training, cases], sort_keys=True).encode()).hexdigest(),
                "results": evidence, "all_results_oracle_checked": True,
                "summary": {"cases": len(evidence),
                            "baseline_route_attempts": sum(len(e["baseline"]["route_attempts"]) for e in evidence),
                            "optimized_route_attempts": sum(len(e["optimized"]["route_attempts"]) for e in evidence),
                            "baseline_cold_calls": sum(e["baseline"]["search_calls"] for e in evidence),
                            "optimized_cold_calls": sum(e["optimized"]["search_calls"] for e in evidence)},
                "scope": "designed controls; second case repeats the mathematical goal with reordered rows",
                "metric_limits": "route counts omit canonicalization, retrieval, replay and feedback; no runtime claim"}
    finally:
        k.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    output = json.dumps(run(), indent=2, sort_keys=True) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(output, encoding="utf-8")
    else:
        print(output, end="")


if __name__ == "__main__":
    main()
