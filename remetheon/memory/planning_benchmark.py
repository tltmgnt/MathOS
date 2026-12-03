"""Frozen-memory synthetic multi-stage planning controls with exhaustive oracle."""
import argparse
import json
from hashlib import sha256
from pathlib import Path
import random

from remetheon.memory.knowledge import Knowledge
from remetheon.memory.abstraction_benchmark import eq, problem
from remetheon.memory.discovery_benchmark import oracle, _check_result
from remetheon.memory.xor_planner import prove_planned


def corpus(seed=1729):
    if type(seed) is not int or not 0 <= seed < 2**32:
        raise ValueError("seed must be an unsigned 32-bit integer")
    rng = random.Random(seed)
    training, tests = [], []
    for i in range(4):
        names = [f"p{i}{c}" for c in "abcde"]
        a, b, c, d, e = names
        x, y, z, w = [rng.randrange(2) for _ in range(4)]
        axioms = [eq((a,b), x), eq((b,c), y), eq((c,d), z), eq((d,e), w)]
        m1, m2 = eq((a,c), x^y), eq((a,d), x^y^z)
        goal = eq((a,e), x^y^z^w)
        training.extend([problem(f"first-{i}", axioms[:2], m1),
                         problem(f"second-{i}", [m1, axioms[2]], m2),
                         problem(f"third-{i}", [m2, axioms[3]], goal)])
        shuffled = list(axioms)
        rng.shuffle(shuffled)
        tests.extend([
            ("three-stage", problem(f"chain-{i}", shuffled, goal), 8),
            ("missing-premise", problem(f"missing-{i}", axioms[1:], goal), 8),
            ("opposite", problem(f"opposite-{i}", shuffled, eq((a,e), goal["rhs"]^1)), 8),
            ("inconsistent", problem(f"conflict-{i}", axioms + [eq((a,b), x^1)], goal), 8),
            ("depth-limited", problem(f"limited-{i}", shuffled, goal), 2)])
    return training, tests


def run(seed=1729):
    training, tests = corpus(seed)
    k = Knowledge(":memory:")
    evidence = []
    try:
        for p in training:
            if not k.prove_xor(p)["lemma_id"]:
                raise RuntimeError("training admission failed")
        before = k.memory.export()
        for family, p, depth in tests:
            baseline = k.prove_xor(p, reuse=False)
            planned = prove_planned(k, p, max_depth=depth)
            expected = oracle(p)
            if any(r["status"] != expected or not _check_result(p, r) for r in (baseline, planned)):
                raise RuntimeError("oracle or certificate mismatch: " + p["id"])
            evidence.append({"family": family, "problem": p, "max_depth": depth,
                             "expected": expected, "baseline": baseline, "planned": planned})
        if before != k.memory.export():
            raise RuntimeError("evaluation mutated training memory")
        def summary(rows):
            return {"cases": len(rows),
                    "planned_hits": sum(r["planned"]["mode"] == "planned" for r in rows),
                    "baseline_search_calls": sum(r["baseline"]["search_calls"] for r in rows),
                    "planner_search_calls": sum(r["planned"]["search_calls"] for r in rows),
                    "rule_checks": sum(r["planned"]["rule_checks"] for r in rows),
                    "explored_steps": sum(r["planned"]["explored_steps"] for r in rows)}
        return {"schema_version": 1, "seed": seed, "training": training,
                "training_memory": before, "results": evidence,
                "corpus_sha256": sha256(json.dumps([training, tests], sort_keys=True).encode()).hexdigest(),
                "summary": summary(evidence),
                "families": {f: summary([r for r in evidence if r["family"] == f])
                             for f in sorted({r["family"] for r in evidence})},
                "all_results_oracle_checked": True,
                "scope": "designed synthetic multi-stage GF(2) controls; depth-limited cases repeat goals",
                "metric_limits": "rule checks and cold calls are not comparable total work; no speedup claim"}
    finally:
        k.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=1729)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    output = json.dumps(run(args.seed), indent=2, sort_keys=True) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(output, encoding="utf-8")
    else:
        print(output, end="")


if __name__ == "__main__":
    main()
