"""Source-derived contextual evaluation using pinned Lean Init propositions.

Source selection and concrete instantiation are authored here; this is not
an independently curated or hidden theorem corpus. Upstream statements are
not treated as proof certificates. Existing kernel admission checks every
supplied record and final proof. No source text is downloaded at runtime.
"""
import argparse
import json

from remetheon.memory.contextual_discovery import ContextualDiscovery
from remetheon.memory.theorem_memory import TheoremMemory, _digest
from scripts.contextual_strategy_benchmark import ARMS, TRUE, compare, eq, graph, rule
from scripts.contextual_strategy_evaluation import (
    CALIBRATION, binary, calibrate, measure_case, rank, summarize,
)


UPSTREAM = "410fab7284703f41660ca2454218dcca9b2ec896"
SOURCES = {
    "and_imp_left": [
        ("src/Init/PropLemmas.lean", "f1ee950b88b17c511fb19c806909a18d249e21c5",
         40, "And.imp_left", "(a → b) → (a ∧ c) → b ∧ c"),
    ],
    "and_imp": [
        ("src/Init/PropLemmas.lean", "f1ee950b88b17c511fb19c806909a18d249e21c5",
         39, "And.imp", "(a → c) → (b → d) → (a ∧ b) → c ∧ d"),
    ],
    "or_comm_forward": [
        ("src/Init/Core.lean", "46b3644d19612366d4ba990f2ef1ba0f30b9047b",
         853, "or_comm", "a ∨ b ↔ b ∨ a"),
    ],
    "nat_add_identities": [
        ("src/Init/Core.lean", "46b3644d19612366d4ba990f2ef1ba0f30b9047b",
         614, "Nat.add_zero", "n + 0 = n"),
        ("src/Init/Data/Nat/Basic.lean", "ea2c6253c7062df2388c1dd4959bba01d7f243e1",
         142, "Nat.zero_add", "0 + n = n"),
    ],
}
CASES = tuple(SOURCES)
# Keep historical default case sets and manifests unchanged.
PROSPECTIVE_CASES = ("and_comm_forward", "and_left_comm_forward")
SOURCES.update({
    "and_comm_forward": [
        ("src/Init/Core.lean", "46b3644d19612366d4ba990f2ef1ba0f30b9047b",
         849, "and_comm", "a ∧ b ↔ b ∧ a"),
    ],
    "and_left_comm_forward": [
        ("src/Init/PropLemmas.lean", "f1ee950b88b17c511fb19c806909a18d249e21c5",
         56, "and_left_comm", "a ∧ b ∧ c ↔ b ∧ a ∧ c"),
    ],
})

CROSS_DOMAIN_CASES = ("nat_mul_identities", "nat_mul_comm_zero")
SOURCES.update({
    "nat_mul_identities": [
        ("src/Init/Data/Nat/Basic.lean", "ea2c6253c7062df2388c1dd4959bba01d7f243e1",
         227, "Nat.mul_one", "n * 1 = n"),
        ("src/Init/Data/Nat/Basic.lean", "ea2c6253c7062df2388c1dd4959bba01d7f243e1",
         230, "Nat.one_mul", "1 * n = n"),
    ],
    "nat_mul_comm_zero": [
        ("src/Init/Data/Nat/Basic.lean", "ea2c6253c7062df2388c1dd4959bba01d7f243e1",
         222, "Nat.mul_comm", "n * m = m * n"),
        ("src/Init/Data/Nat/Basic.lean", "ea2c6253c7062df2388c1dd4959bba01d7f243e1",
         202, "Nat.mul_zero", "n * 0 = 0"),
    ],
})


def provenance(name):
    return [{"repository": "leanprover/lean4", "commit": UPSTREAM,
             "path": path, "blob": blob, "line": line,
             "declaration": decl, "statement": statement,
             "url": f"https://github.com/leanprover/lean4/blob/{UPSTREAM}/{path}#L{line}"}
            for path, blob, line, decl, statement in SOURCES[name]]


def add_identity(mem, n, left_zero):
    a, b = (0, n) if left_zero else (n, 0)
    target = graph({"op": "const", "name": "Nat.add"},
                   {"op": "nat", "value": a}, {"op": "nat", "value": b},
                   {"op": "app", "fn": 0, "args": [1, 2]},
                   {"op": "nat", "value": n}, {"op": "eq", "left": 3, "right": 4})
    term = graph({"op": "const", "name": "Eq.refl"}, {"op": "nat", "value": n},
                 {"op": "app", "fn": 0, "args": [1]})
    return target, mem.admit(target, {"kind": "term", "term": term})


def mul_equality(mem, a, b, *, commuted=False):
    nodes = [{"op": "const", "name": "Nat.mul"}, {"op": "nat", "value": a},
             {"op": "nat", "value": b}, {"op": "app", "fn": 0, "args": [1, 2]}]
    nodes.append({"op": "app", "fn": 0, "args": [2, 1]} if commuted else
                 {"op": "nat", "value": a*b})
    target = graph(*nodes, {"op": "eq", "left": 3, "right": 4})
    term = graph({"op": "const", "name": "Eq.refl"}, {"op": "nat", "value": a*b},
                 {"op": "app", "fn": 0, "args": [1]})
    return target, mem.admit(target, {"kind": "term", "term": term})


def source_fixture(mem, name):
    if name == "and_imp_left":
        a, b, c = eq(11), eq(12), eq(13)
        return ContextualDiscovery(mem, [binary("arrow", a, b), binary("and", a, c)],
                                   binary("and", b, c)), [rule(mem, TRUE, 81)]
    if name == "and_imp":
        a, b, c, d = (eq(n) for n in (21, 22, 23, 24))
        return ContextualDiscovery(mem, [binary("arrow", a, c), binary("arrow", b, d),
                                        binary("and", a, b)], binary("and", c, d)), [
                                            rule(mem, TRUE, 82)]
    if name == "or_comm_forward":
        a, b = eq(31), eq(32)
        return ContextualDiscovery(mem, [binary("or", a, b)], binary("or", b, a)), [
            rule(mem, TRUE, 83)]
    if name == "nat_add_identities":
        a, ra = add_identity(mem, 5, False)
        b, rb = add_identity(mem, 7, True)
        return ContextualDiscovery(mem, [], binary("and", a, b)), [
            rule(mem, TRUE, 84), ra, rb]
    if name == "and_comm_forward":
        a, b = eq(121), eq(122)
        return ContextualDiscovery(mem, [binary("and", a, b)],
                                   binary("and", b, a)), [rule(mem, TRUE, 85)]
    if name == "and_left_comm_forward":
        a, b, c = (eq(n) for n in (131, 132, 133))
        return ContextualDiscovery(mem, [binary("and", a, binary("and", b, c))],
                                   binary("and", b, binary("and", a, c))), [
                                       rule(mem, TRUE, 86)]
    if name == "nat_mul_identities":
        a, ra = mul_equality(mem, 6, 1)
        b, rb = mul_equality(mem, 1, 9)
        return ContextualDiscovery(mem, [], binary("and", a, b)), [
            rule(mem, TRUE, 87), ra, rb]
    if name == "nat_mul_comm_zero":
        a, ra = mul_equality(mem, 3, 4, commuted=True)
        b, rb = mul_equality(mem, 8, 0)
        return ContextualDiscovery(mem, [], binary("and", a, b)), [
            rule(mem, TRUE, 88), ra, rb]
    raise ValueError("unknown source-derived case")


def run(*, check_cap=128, work_cap=5_000_000, timeout=30):
    calibration = [measure_case(name, check_cap=check_cap, work_cap=work_cap,
                                timeout=timeout) for name in CALIBRATION]
    policy = calibrate(calibration)
    reports = []
    # Policy is frozen before constructing any source-derived evaluation case.
    for name in CASES:
        mem = TheoremMemory(":memory:", timeout=timeout)
        try:
            ctx, records = source_fixture(mem, name)
            report = compare(ctx, records, check_cap=check_cap, work_cap=work_cap, arms=ARMS)
            reports.append({"case": name, "sources": provenance(name), **report})
        finally:
            mem.close()
    scores = summarize(reports)
    chosen = policy["chosen"]
    best = rank(scores)[0]
    manifest = [{"case": r["case"], "sources": r["sources"],
                 "goal": r["goal"], "baseline": r["baseline"], "records": r["records"]}
                for r in reports]
    return {"schema": "mathos.source-derived-evaluation/v1",
            "corpus": "authored_closed_instances_of_pinned_upstream_declarations",
            "upstream_commit": UPSTREAM, "manifest": manifest,
            "manifest_id": _digest(manifest), "policy": policy,
            "summary": {"chosen": chosen, "chosen_scores": scores[chosen],
                        "all_arm_scores": scores, "retrospective_best_fixed_arm": best,
                        "success_shortfall": scores[best]["successes"] - scores[chosen]["successes"],
                        "generalization_certification": "NOT_CERTIFIED"},
            "calibration_runs": calibration, "evaluation_runs": reports}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check-cap", type=int, default=128)
    parser.add_argument("--work-cap", type=int, default=5_000_000)
    parser.add_argument("--timeout", type=float, default=30)
    args = parser.parse_args()
    print(json.dumps(run(check_cap=args.check_cap, work_cap=args.work_cap,
                         timeout=args.timeout), sort_keys=True), flush=True)


if __name__ == "__main__":
    main()
