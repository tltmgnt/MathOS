"""Synthetic topology controls; independent truth-table oracle and replay."""
import argparse
import json
from pathlib import Path
from hashlib import sha256

from remetheon.memory.knowledge import Knowledge
from remetheon.memory.abstraction_benchmark import eq, problem
from remetheon.memory.adaptive_discovery import AdaptiveDiscovery
from remetheon.memory.discovery_benchmark import oracle, _check_result
from remetheon.memory.xor_topology import analyze_topology


def run():
    source = problem("source", [eq("abc", 1), eq("c", 0)], eq("ab", 1))
    axioms = [eq("a", 1), eq("bc", 0), eq("c", 0)]
    cases = [
        ("bridge", problem("bridge", axioms, eq("ab", 1)), "gap-plan"),
        ("missing", problem("missing", axioms[::2], eq("ab", 1)), "cold"),
        ("opposite", problem("opposite", axioms, eq("ab", 0)), "cold"),
        ("inconsistent", problem("conflict", axioms + [eq("a", 0)], eq("ab", 1)), "cold"),
    ]
    k = Knowledge(":memory:")
    try:
        if not k.prove_xor(source)["lemma_id"]:
            raise RuntimeError("training admission failed")
        frozen = k.memory.export()
        evidence = []
        for family, p, expected_route in cases:
            topology = analyze_topology(k, p)
            # Separate sessions isolate the effect of the opt-in route.
            baseline = AdaptiveDiscovery(k).prove(p)
            result = AdaptiveDiscovery(k).prove(p, topology=True)
            expected = oracle(p)
            if any(r["status"] != expected or not _check_result(p, r) for r in (baseline, result)):
                raise RuntimeError("oracle or evidence mismatch: " + p["id"])
            if result["mode"] != expected_route or baseline["mode"] != "cold":
                raise RuntimeError("designed route control failed: " + p["id"])
            evidence.append({"family": family, "problem": p, "expected": expected,
                             "topology": topology, "baseline": baseline, "topological": result})
        if k.memory.export() != frozen:
            raise RuntimeError("evaluation mutated memory")
        return {"schema_version": 1, "training": [source], "training_memory": frozen,
                "corpus_sha256": sha256(json.dumps([source, cases], sort_keys=True).encode()).hexdigest(),
                "results": evidence, "all_results_oracle_checked": True,
                "summary": {"cases": len(evidence),
                            "gap_hits": sum(r["topological"]["mode"] == "gap-plan" for r in evidence),
                            "baseline_cold_calls": sum(r["baseline"]["search_calls"] for r in evidence),
                            "topological_cold_calls": sum(r["topological"]["search_calls"] for r in evidence)},
                "scope": "four designed finite GF(2) topology controls; not independent research holdout",
                "metric_limits": "cold calls omit replay, topology and synthesis cost; no speedup claim"}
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
