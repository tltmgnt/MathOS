"""Synthetic paired controls for linear-support schema transfer and composition."""
import argparse
import json
from hashlib import sha256
from pathlib import Path

from remetheon.memory.knowledge import Knowledge
from remetheon.memory.abstraction_benchmark import eq, problem
from remetheon.memory.discovery_benchmark import oracle, _check_result
from remetheon.memory.recursive_optimization import RecursiveOptimizer
from remetheon.memory.higher_abstraction import SchemaOptimizer, discover_schemas
from remetheon.memory.registry import XOR, encode, xor_problem
from remetheon.memory.xor_transfer import PROVED


def run():
    training = [
        problem("source-one", [eq("a", 0), eq("b", 0)], eq("ab", 0)),
        problem("source-two", [eq("uv", 0), eq("vw", 0)], eq("uw", 0)),
    ]
    rows = [eq("x", 1), eq("y", 0), eq("z", 1)]
    cases = [
        ("linear-transfer", problem("transfer", [eq("xy", 1), eq("yz", 0)], eq("xz", 1))),
        ("composition", problem("compose", rows, eq("xyz", 0))),
        ("opposite", problem("opposite", rows, eq("xyz", 1))),
        ("missing", problem("missing", rows[:2], eq("xyz", 0))),
        ("inconsistent", problem("conflict", rows + [eq("x", 0)], eq("xyz", 0))),
    ]
    k = Knowledge(":memory:")
    try:
        for p in training:
            if not k.prove_xor(p)["lemma_id"] or oracle(p) != PROVED:
                raise RuntimeError("training admission failed")
        frozen = k.memory.export()
        hierarchy = discover_schemas(k)
        records = []
        for family, p in cases:
            baseline = RecursiveOptimizer(k).prove(p)
            schema = SchemaOptimizer(k).prove(p)
            expected = oracle(p)
            for r in (baseline, schema):
                if r["status"] != expected or not _check_result(p, r):
                    raise RuntimeError("oracle or replay mismatch: " + p["id"])
            for step in schema.get("plan", []) if schema["mode"] == "schema-plan" else []:
                candidate = problem("step", p["axioms"], step["conclusion"])
                if not k.registry.verify(encode(XOR, xor_problem(candidate)), step["certificate"]):
                    raise RuntimeError("intermediate replay failed")
            records.append({"family": family, "problem": p, "expected": expected,
                            "baseline": baseline, "schema": schema})
        if hierarchy["source_count"] != 2 or hierarchy["class_count"] != 1:
            raise RuntimeError("designed compression control failed")
        if [r["schema"]["mode"] for r in records[:2]] != ["schema-plan", "schema-plan"]:
            raise RuntimeError("designed schema transfer control failed")
        if records[1]["schema"]["plan_depth"] != 2:
            raise RuntimeError("designed composition control failed")
        if k.memory.export() != frozen:
            raise RuntimeError("evaluation mutated verified memory")
        return {"schema_version": 1, "training": training, "training_memory": frozen,
                "corpus_sha256": sha256(json.dumps([training, cases], sort_keys=True).encode()).hexdigest(),
                "hierarchy": hierarchy, "results": records, "all_results_oracle_checked": True,
                "summary": {"cases": len(records),
                            "schema_hits": sum(r["schema"]["mode"] == "schema-plan" for r in records),
                            "baseline_cold_calls": sum(r["baseline"]["search_calls"] for r in records),
                            "schema_cold_calls": sum(r["schema"]["search_calls"] for r in records)},
                "scope": "designed synthetic controls; not independently held-out mathematical research",
                "metric_limits": "cold calls omit canonicalization, subset enumeration, consistency and replay costs"}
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
