"""Designed cross-domain controls with independent assignment enumeration."""
import argparse
import json
from hashlib import sha256
from itertools import product
from pathlib import Path

from remetheon.memory.knowledge import Knowledge
from remetheon.memory.cross_domain_discovery import (
    hybrid_prove, verify_hybrid, discover_hybrid,
)
from remetheon.memory.xor_transfer import PROVED


def corpus():
    chain = [[1, -2], [-1, 2], [2, -3], [-2, 3]]
    def case(name, n, cnf, variables, rhs):
        return {"name": name, "n": n, "cnf": cnf,
                "goal": {"variables": variables, "rhs": rhs}}
    return [
        case("affine-chain", 3, chain, ["x1", "x3"], 0),
        case("opposite", 3, chain, ["x1", "x3"], 1),
        case("free-coordinate", 4, chain, ["x4"], 0),
        case("contradiction", 3, [[1], [-1]], ["x2"], 0),
        case("nonaffine-entailed", 3, [[1, 2], [3]], ["x3"], 1),
        case("nonaffine-refuted", 2, [[1, 2]], ["x1", "x2"], 0),
        case("full-space", 0, [], [], 0),
        case("empty-space", 0, [[]], [], 1),
    ]


def independent(case):
    models, counter = 0, 0
    for bits in product((0, 1), repeat=case["n"]):
        if not all(any(bits[abs(lit)-1] == int(lit > 0) for lit in c)
                   for c in case["cnf"]):
            continue
        models += 1
        goal = case["goal"]
        if sum(bits[int(v[1:])-1] for v in goal["variables"]) % 2 != goal["rhs"]:
            counter += 1
    status = "INCONSISTENT_AXIOMS" if not models else "COUNTERMODEL_FOUND" if counter else PROVED
    return status, models


def run():
    cases = corpus()
    k = Knowledge(":memory:")
    try:
        before = k.memory.export()
        records = []
        for c in cases:
            result = hybrid_prove(k, c["n"], c["cnf"], c["goal"])
            expected, models = independent(c)
            if (result["status"] != expected or result["correspondence"]["model_count"] != models
                    or not verify_hybrid(k.registry, result)):
                raise RuntimeError("independent oracle or evidence disagreement: " + c["name"])
            records.append({"case": c, "expected": expected, "result": result})
        discovery = discover_hybrid(k, 3, cases[0]["cnf"], limit=14)
        for r in discovery["records"]:
            c = {"n": 3, "cnf": cases[0]["cnf"], "goal": r["goal"]}
            if r["status"] != independent(c)[0] or not verify_hybrid(k.registry, r):
                raise RuntimeError("discovery oracle or evidence disagreement")
        if before != k.memory.export():
            raise RuntimeError("read-only evaluation mutated verified memory")
        return {"schema_version": 1, "records": records, "discovery": discovery,
                "corpus_sha256": sha256(json.dumps(cases, sort_keys=True).encode()).hexdigest(),
                "summary": {"cases": len(records),
                            "dual_domain_cases": sum(r["result"]["algebra"] is not None for r in records),
                            "sat_only_cases": sum(r["result"]["algebra"] is None for r in records),
                            "discovery_evaluations": len(discovery["records"]),
                            "discovery_verified": discovery["verified"]},
                "all_results_oracle_checked": True,
                "scope": "designed finite Boolean controls; no external holdout or novelty claim"}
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
