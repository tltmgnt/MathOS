"""Finite differential bridge: actual encoder/search versus direct assignments.

Not a proof of arbitrary Python execution. No antichain computation here.
"""
from itertools import combinations
import random

from tools import tga_dual_certificate as c


def require(ok, message):
    if not ok:
        raise ValueError(message)


def evaluate(leaves, cs, bs):
    require(len(leaves) <= 8, "finite bridge oracle size")
    clauses = c.coverage_clauses(leaves, cs, bs)
    expected = [tuple(-(leaves.index(x)+1) for x in sorted(s)) for s in cs]
    expected += [tuple(leaves.index(x)+1 for x in sorted(s)) for s in bs]
    require(clauses == expected, "signed clause translation")
    L = set(leaves)
    uncovered = []
    assignments = 0
    for size in range(len(leaves)+1):
        for row in combinations(leaves, size):
            selected = set(row)
            direct = not any(set(s) <= selected for s in cs) and not any(
                set(s) <= L-selected for s in bs)
            truth = [x in selected for x in leaves]
            encoded = all(any(truth[abs(lit)-1] == (lit > 0) for lit in clause)
                          for clause in clauses)
            require(direct == encoded, "coverage translation mismatch")
            if direct:
                uncovered.append(list(row))
            assignments += 1
    budget = c.Budget(c.Limits())
    witness = c.uncovered_assignment(clauses, len(leaves), budget)
    require((witness is None) == (not uncovered), "coverage search verdict mismatch")
    decoded = None if witness is None else [leaves[i-1] for i in witness]
    if witness is not None:
        require(witness == sorted(set(witness)) and
                all(type(i) is int and 1 <= i <= len(leaves) for i in witness),
                "invalid witness")
        require(decoded in uncovered, "invalid uncovered witness")
    return {"leaves": leaves, "completions": cs, "blockers": bs,
            "clauses": clauses, "assignments": assignments,
            "uncovered_count": len(uncovered), "witness": decoded,
            "search_branches": budget.branches}


def run(baseline):
    results = []
    for name, row in sorted(baseline.items()):
        leaves = sorted(k for k,v in row["graph"].items() if v["state"] == "open")
        if len(leaves) > 8:
            continue
        p = row["certificate"]
        cs, bs = p["completions"], p["blockers"]
        variants = [("original", cs, bs)]
        if cs:
            variants.append(("omit_completion", cs[1:], bs))
        if bs:
            variants.append(("omit_blocker", cs, bs[1:]))
        for variant, left, right in variants:
            record = evaluate(leaves, left, right)
            require(bool(record["uncovered_count"]) == (variant != "original"),
                    "coverage mutation not distinguished")
            results.append({"case": name, "variant": variant, **record})
    rng = random.Random(711406)
    for i in range(256):
        leaves = [f"x{j}" for j in range(rng.randint(0, 8))]
        def family():
            return [sorted(x for x in leaves if rng.choice((True, False)))
                    for _ in range(rng.randint(0, 8))]
        results.append({"case": f"arbitrary-{i:03d}", "variant": "arbitrary",
                        **evaluate(leaves, family(), family())})
    require(results, "empty bridge campaign")
    return {"cases": results, "case_count": len(results),
            "assignments_checked": sum(r["assignments"] for r in results),
            "sat_cases": sum(r["witness"] is not None for r in results),
            "unsat_cases": sum(r["witness"] is None for r in results),
            "scope": "finite differential encoder/search checks; not implementation proof"}
