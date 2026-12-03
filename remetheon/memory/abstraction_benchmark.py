"""Reproducible, synthetic renamed and composed GF(2) proof controls."""
import argparse
import json
from pathlib import Path
import random
from hashlib import sha256

from remetheon.memory.knowledge import Knowledge
from remetheon.memory.discovery_benchmark import oracle, _check_result
from remetheon.memory.xor_abstraction import prove_renamed, prove_composed, abstract_support
from remetheon.memory.xor_transfer import PROVED


def eq(vs, rhs):
    return {"variables": list(vs), "rhs": rhs}


def problem(identifier, axioms, conclusion):
    return {"id": identifier, "axioms": axioms, "conclusion": conclusion}


def run(seed=1729):
    if type(seed) is not int or not 0 <= seed < 2**32:
        raise ValueError("seed must be an unsigned 32-bit integer")
    rng = random.Random(seed)
    evidence = []
    k = Knowledge(":memory:")
    try:
        x, y, z = (rng.randrange(2) for _ in range(3))
        a, b, c, d = (eq(vs, bit) for vs, bit in [
            (("a", "b"), x), (("b", "c"), y), (("a", "c"), x ^ y), (("c", "d"), z)])
        goal = eq(("a", "d"), x ^ y ^ z)
        train = [problem("source-one", [a, b], c), problem("source-two", [c, d], goal)]
        ids = [k.prove_xor(p)["lemma_id"] for p in train]
        if not all(ids):
            raise RuntimeError("source admission failed")
        before = k.memory.export()
        for i in range(6):
            u, v, w, q = [f"r{i}{s}" for s in "abcd"]
            premises = [eq((u, v), x), eq((v, w), y), eq((w, q), z)]
            rng.shuffle(premises)
            target = problem(f"renamed-{i}", premises, eq((u, w), x ^ y))
            negative = problem(f"negative-{i}", premises, eq((u, w), x ^ y ^ 1))
            missing = problem(f"missing-{i}", [eq((u, v), x)], eq((u, w), x ^ y))
            inconsistent = problem(f"inconsistent-{i}", premises + [eq((u, v), x ^ 1)],
                                   eq((u, w), x ^ y))
            for family, p in [("renamed", target), ("opposite", negative),
                              ("missing", missing), ("inconsistent", inconsistent)]:
                cold = k.prove_xor(p, reuse=False)
                result = prove_renamed(k, p, ids)
                evidence.append({"family": family, "problem": p, "baseline": cold, "result": result})
        composed = problem("composed", [a, b, d], goal)
        missing = problem("composition-missing", [a, d], goal)
        for family, p in [("composition", composed), ("composition-missing", missing)]:
            evidence.append({"family": family, "problem": p, "baseline": k.prove_xor(p, reuse=False),
                             "result": prove_composed(k, p, *ids)})
        for row in evidence:
            p = row["problem"]
            expected = oracle(p)
            for r in (row["baseline"], row["result"]):
                if r["status"] != expected or not _check_result(p, r):
                    raise RuntimeError("oracle or evidence mismatch: " + p["id"])
            row["expected"] = expected
        if before != k.memory.export():
            raise RuntimeError("evaluation mutated memory")
        def summary(rows):
            return {"cases": len(rows),
                    "renamed_hits": sum(r["result"]["mode"] == "renamed" for r in rows),
                    "composition_hits": sum(r["result"]["mode"] == "composed" for r in rows),
                    "baseline_search_calls": sum(r["baseline"]["search_calls"] for r in rows),
                    "reuse_search_calls": sum(r["result"]["search_calls"] for r in rows),
                    "mapping_attempts": sum(r["result"]["mapping_attempts"] for r in rows)}
        return {"schema_version": 1, "seed": seed, "training": train, "training_memory": before,
                "corpus_sha256": sha256(json.dumps({"train": train, "test": [r["problem"] for r in evidence]},
                                                    sort_keys=True).encode()).hexdigest(),
                "abstract_supports": [abstract_support(k, lid) for lid in ids],
                "summary": summary(evidence),
                "families": {f: summary([r for r in evidence if r["family"] == f])
                             for f in sorted({r["family"] for r in evidence})},
                "results": evidence, "all_results_oracle_checked": True,
                "scope": "designed synthetic GF(2) controls, not independently held-out mathematics",
                "metric_limits": "search calls omit lookup, matching, consistency, replay and training; no speedup claim"}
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
