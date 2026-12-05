"""Paired operation-count and independent oracle evidence for wide parity research."""
import argparse
import json
import random
from hashlib import sha256
from pathlib import Path
from time import perf_counter_ns

from remetheon.memory.knowledge import Knowledge
from remetheon.memory.wide_xor import PROVED, COUNTER, INCONSISTENT, solve, normalize, compile_cnf
from remetheon.memory.scalable_research import wide_bridge, verify_bridge, research_batch


def eq(names, rhs):
    return {"variables": list(names), "rhs": rhs}


def corpus(seed):
    rng = random.Random(seed)
    small = []
    for i in range(64):
        def equation():
            return eq([v for v in "abcde" if rng.randrange(2)], rng.randrange(2))
        small.append({"id": f"random-{i}", "axioms": [equation() for _ in range(1+rng.randrange(8))],
                      "conclusion": equation()})
    return small


def independent(raw):
    p = normalize(raw)
    names = sorted({v for e in p["axioms"] + [p["conclusion"]] for v in e["variables"]})
    count = counter = 0
    for a in range(1 << len(names)):
        values = {v: (a >> i) & 1 for i, v in enumerate(names)}
        def holds(e):
            return sum(values[v] for v in e["variables"]) % 2 == e["rhs"]
        if all(holds(e) for e in p["axioms"]):
            count += 1
            counter += not holds(p["conclusion"])
    return INCONSISTENT if not count else COUNTER if counter else PROVED


def run(seed=1729, *, timing=False):
    small = corpus(seed)
    k = Knowledge(":memory:")
    try:
        frozen = k.memory.export()
        oracle_rows = []
        for p in small:
            r = wide_bridge(k, p)
            if r["algebra"]["status"] != independent(p) or not verify_bridge(k.registry, r):
                raise RuntimeError("small oracle disagreement")
            if r["sat"]["status"] != "verified":
                raise RuntimeError("small SAT certificate unavailable")
            oracle_rows.append({"problem": p, "report": r})
        growth = []
        for width in (8, 16, 32, 64, 128, 256):
            names = [f"x{i:03d}" for i in range(width)]
            p = {"id": "encoding", "axioms": [eq(names, 1)], "conclusion": eq(names[:1], 0)}
            c = compile_cnf(p)
            expected = 4*(width-1)+2
            if len(c["cnf"]) != expected:
                raise RuntimeError("encoding size disagreement")
            growth.append({"width": width, "auxiliary_variables": len(c["gates"]),
                           "chain_clauses": len(c["cnf"]),
                           "direct_clauses_theoretical": (1 << (width-1)) + 1})
        batches = []
        for n in (16, 32, 64, 128, 256):
            names = [f"x{i:03d}" for i in range(n)]
            rows = [eq(names[:1], 1)] + [eq(names[i:i+2], 0) for i in range(n-1)]
            rows += [eq(names[i:i+1], 1) for i in range(min(16, n))]
            p = {"id": "chain", "axioms": rows, "conclusion": eq(names[-1:], 1)}
            goals = [eq(names[i:i+1], rhs) for i in (0, n//2, n-1) for rhs in (0, 1)]
            start = perf_counter_ns() if timing else None
            independent_results = [solve({**p, "conclusion": g}) for g in goals]
            independent_ns = perf_counter_ns() - start if timing else None
            start = perf_counter_ns() if timing else None
            batch = research_batch(k, p, goals)
            hybrid_ns = perf_counter_ns() - start if timing else None
            for goal, expected, result in zip(goals, independent_results, batch["records"]):
                expected_status = PROVED if goal["rhs"] == 1 else COUNTER
                if (result["algebra"]["status"] != expected_status
                        or expected["status"] != expected_status
                        or not verify_bridge(k.registry, result)):
                    raise RuntimeError("wide chain disagreement")
            cold = sum(r["row_xors"] for r in independent_results)
            reused = batch["setup_row_xors"] + batch["query_row_xors"]
            if not reused < cold:
                raise RuntimeError("designed elimination reuse control failed")
            batches.append({"variables": n, "queries": len(goals),
                            "independent_row_xors": cold, "reused_row_xors": reused,
                            "sat_verified": batch["sat_verified"],
                            "records": batch["records"],
                            "independent_algebra_ns": independent_ns, "hybrid_batch_ns": hybrid_ns})
        if k.memory.export() != frozen:
            raise RuntimeError("benchmark mutated memory")
        return {"schema_version": 1, "seed": seed, "small_corpus_sha256": sha256(
                    json.dumps(small, sort_keys=True).encode()).hexdigest(),
                "oracle_cases": oracle_rows, "encoding_growth": growth, "batches": batches,
                "summary": {"oracle_cases": len(oracle_rows), "wide_queries": sum(b["queries"] for b in batches),
                            "sat_verified_wide_queries": sum(b["sat_verified"] for b in batches)},
                "timing_enabled": timing,
                "scope": "seeded small oracle and designed wide chain controls; no independent external holdout",
                "metric_limits": "row XOR counts omit copying, compilation, SAT and replay; optional timings compare different workloads, not a speedup"}
    finally:
        k.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=1729)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--timing", action="store_true")
    args = parser.parse_args()
    output = json.dumps(run(args.seed, timing=args.timing), indent=2, sort_keys=True) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(output, encoding="utf-8")
    else:
        print(output, end="")


if __name__ == "__main__":
    main()
