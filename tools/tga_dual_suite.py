"""Generate and independently verify dual certificates for scoped TGA controls."""
import argparse
from itertools import combinations
import json
from pathlib import Path
import random

from remetheon.proof_analysis.gap_analysis import Claim, models
from remetheon.proof_analysis.tga_engine import solve, minimal_blockers
from remetheon.proof_analysis.recursive_gaps import analyze_recursive
from tools import tga_dual_certificate as check


def derived(*routes):
    return Claim("derived", "derived", tuple(routes))


def oracle(graph, target):
    """Small independent exhaustive oracle, synchronous truth closure."""
    leaves = sorted(k for k, c in graph.items() if c.state == "open")
    if len(leaves) > 8:
        raise ValueError("oracle size")
    def closes(selection):
        known = set(selection) | {k for k, c in graph.items() if c.state == "established_external"}
        while True:
            new = known | {k for k, c in graph.items() if c.state == "derived"
                           and any(set(route) <= known for route in c.routes)}
            if new == known:
                return target in known
            known = new
    completions, blockers = [], []
    for size in range(len(leaves)+1):
        for selected in combinations(leaves, size):
            s = set(selected)
            if closes(s) and not any(old <= s for old in completions):
                completions.append(s)
            if not closes(set(leaves)-s) and not any(old <= s for old in blockers):
                blockers.append(s)
    return [sorted(s) for s in completions], [sorted(s) for s in blockers], 2**len(leaves)


def random_graph(rng, recursive):
    g = {f"x{i}": Claim(f"x{i}", "open") for i in range(rng.randint(1, 6))}
    g["e"] = Claim("external assumption", "established_external")
    derived_keys = [f"d{i}" for i in range(rng.randint(1, 6))]
    for key in derived_keys:
        pool = list(g) if not recursive else sorted(set(g) | set(derived_keys))
        routes = tuple(tuple(rng.choices(pool, k=rng.randint(1, 3)))
                       for _ in range(rng.randint(1, 3)))
        g[key] = derived(*routes)
    return g, derived_keys[-1]


def evaluate(g, target, recursive=False, oracle_required=False):
    generated = (analyze_recursive(g, target) if recursive else solve(g, target)[0])
    cs = generated["minimal_completion_sets"]
    bs = minimal_blockers(cs)
    if oracle_required:
        a, b, count = oracle(g, target)
        if (cs, bs) != (a, b):
            raise ValueError("generator differs from independent truth table")
    else:
        count = 0
    result = check.verify(g, target, cs, bs)
    packet = {"schema": "remetheon.tga.dual-certificate/1",
              "graph_sha256": result["graph_sha256"], "target": target,
              "completions": cs, "blockers": bs}
    if check.verify_packet(g, target, packet) != result:
        raise ValueError("packet replay mismatch")
    return {"certificate": packet, "verification": result, "oracle_assignments": count,
            "graph": {k: {"label": c.label, "state": c.state, "routes": c.routes,
                           "note": c.note} for k,c in sorted(g.items())}}


def suite():
    results = {}
    for name, graph in models().items():
        results["modeled-" + name] = evaluate(graph, "target", oracle_required=True)
    rng = random.Random(710406)
    for recursive in (False, True):
        for i in range(128):
            g, target = random_graph(rng, recursive)
            results[("recursive" if recursive else "dag") + f"-{i:03d}"] = evaluate(
                g, target, recursive, oracle_required=True)
    for kind in ("and", "or"):
        g = {f"x{i:03d}": Claim(f"x{i:03d}", "open") for i in range(64)}
        routes = (tuple(g),) if kind == "and" else tuple((k,) for k in g)
        g["target"] = derived(*routes)
        results["64-leaf-" + kind] = evaluate(g, "target")
    g = {f"x{i:02d}": Claim(f"x{i:02d}", "open") for i in range(24)}
    keys = tuple(g)
    g["target"] = derived(keys[:12], keys[12:])
    results["24-leaf-two-routes"] = evaluate(g, "target")
    g = {"x": Claim("x", "open")}
    prev = "x"
    for i in range(2000):
        key = f"d{i:04d}"
        g[key] = derived((prev,))
        prev = key
    results["deep-2000"] = evaluate(g, prev)
    g = {"a": derived(("b",)), "b": derived(("a",))}
    results["ungrounded-cycle"] = evaluate(g, "a", True, True)
    g["external"] = Claim("external assumption", "established_external")
    g["b"] = derived(("a",), ("external",))
    results["grounded-cycle"] = evaluate(g, "a", True, True)
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    results = suite()
    args.output.mkdir(parents=True, exist_ok=False)
    report = {"schema": "remetheon.tga.dual-suite/1", "seed": 710406,
              "cases": len(results),
              "oracle_assignments": sum(r["oracle_assignments"] for r in results.values()),
              "larger_than_ten_open": sum(r["verification"]["open_leaves"] > 10 for r in results.values()),
              "max_open_leaves": max(r["verification"]["open_leaves"] for r in results.values()),
              "max_work_units": max(r["verification"]["work_units"] for r in results.values()),
              "max_search_branches": max(r["verification"]["search_branches"] for r in results.values()),
              "mathematical_certification": "NOT_CERTIFIED"}
    for name, value in (("cases.json", results), ("summary.json", report)):
        (args.output / name).write_text(json.dumps(value, indent=2, sort_keys=True) + "\n",
                                        encoding="utf-8")
    import hashlib
    (args.output / "SHA256SUMS").write_text("".join(
        hashlib.sha256(p.read_bytes()).hexdigest() + "  " + p.name + "\n"
        for p in sorted(args.output.iterdir())), encoding="ascii")
    print(json.dumps(report, sort_keys=True))


if __name__ == "__main__":
    main()
