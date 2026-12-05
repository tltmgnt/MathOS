"""Constructive polynomial discovery and independent carrier analogies.

Reuse the existing exact Nat polynomial and telescoping certificate engines.
Normal-form equality and algebraic analogy are discovery hints, not Lean
evidence. Every carrier receives its own exact proof and replay.
"""
from fractions import Fraction
from math import comb, lcm

from remetheon.memory.theorem_memory import MATHLIB_PROFILE, ReplayFailure, _contract
from remetheon.proof_analysis.research_cost import charge_work, limit_discovery_cost
from remetheon.proof_analysis.tga_engine import ResourceLimitError
from mathos.research import nat_conjectures as nat
from mathos.research.symbolic_polynomials import _trace, _pack, certify, verify
from mathos.research.symbolic_sequences import (
    summation_certificate, verify_summation, summation_graph,
)

CARRIERS = ("Nat", "Int", "Rat", "Real", "Complex")


def identity_candidates(universe):
    """Find equal normal forms in the supplied finite expression DAG.

    Emit a spanning set of equality proposals, not all quadratic pairs.
    Their certificates are generated independently on demand.
    """
    u = nat._read(universe)
    charge_work(len(u["nodes"]))
    trace = _trace(u)
    representatives = {}
    for i, polynomial in enumerate(trace):
        charge_work(1 + len(polynomial))
        key = tuple((m, c) for m, c in sorted(polynomial.items()))
        previous = representatives.setdefault(key, i)
        if previous != i and u["nodes"][previous] != u["nodes"][i]:
            yield previous, i


def analogy_graph(universe, left, right, carrier):
    """Translate the same +/* skeleton to one reviewed concrete carrier."""
    if carrier not in CARRIERS:
        raise ValueError("unsupported algebraic carrier")
    u = nat._read(universe)
    if any(type(i) is not int or not 0 <= i < len(u["nodes"]) for i in (left, right)):
        raise ValueError("invalid identity roots")
    nodes = []
    def emit(op, **fields):
        charge_work(1 + len(fields.get("args", ())))
        nodes.append({"op": op, **fields})
        return len(nodes) - 1
    typ = emit("const", name=carrier)
    add = emit("const", name="HAdd.hAdd")
    mul = emit("const", name="HMul.hMul")
    cast = emit("const", name="Nat.cast") if carrier != "Nat" else None
    variables = [emit("var", binder=i) for i in range(u["variables"])]
    refs = []
    for node in u["nodes"]:
        charge_work(1)
        op = node["op"]
        if op == "var":
            root = variables[node["index"]]
        elif op == "nat":
            root = emit("nat", value=node["value"])
            if cast is not None:
                root = emit("app", fn=cast, args=[root])
                root = emit("ascribe", left=root, right=typ)
        else:
            root = emit("app", fn=add if op == "add" else mul,
                        args=[refs[node["left"]], refs[node["right"]]])
            root = emit("ascribe", left=root, right=typ)
        refs.append(root)
    root = emit("eq", left=refs[left], right=refs[right])
    for i in reversed(range(u["variables"])):
        root = emit("forall", binder=i, domain=typ, body=root)
    graph = {"nodes": nodes, "root": root}
    _contract(MATHLIB_PROFILE, graph)
    return graph


def synthesize_summation(universe, summand):
    """Construct a scaled polynomial antidifference by triangular elimination.

    Solve Q(n+1)-Q(n)=p(n), Q(0)=0 over exact rationals. Clear
    denominators using a positive scale, then translate the resulting
    nonnegative integer coefficients to the existing Nat polynomial IR.
    Negative coefficients are reported as an unsupported representation,
    not as a failure of the mathematical recurrence.
    """
    u = nat._read(universe)
    if u["variables"] != 1 or type(summand) is not int or not 0 <= summand < len(u["nodes"]):
        raise ValueError("one-variable summand required")
    charge_work(len(u["nodes"]))
    p = _trace(u)[summand]
    degree = max((m[0] for m in p), default=0)
    charge_work(degree + 1)
    residual = {m[0]: Fraction(c) for m, c in p.items()}
    coefficients = {}
    for power in reversed(range(1, degree + 2)):
        charge_work(1)
        coefficient = residual.get(power - 1, Fraction(0)) / power
        if coefficient:
            coefficients[power] = coefficient
            for j in range(power):
                charge_work(1)
                residual[j] = residual.get(j, Fraction(0)) - coefficient * comb(power, j)
    if any(residual.values()):
        raise ArithmeticError("antidifference elimination failed")
    scale = 1
    for coefficient in coefficients.values():
        charge_work(1)
        scale = lcm(scale, coefficient.denominator)
    integral = {k: int(v * scale) for k, v in coefficients.items()}
    if any(v < 0 for v in integral.values()):
        return {"status": "unsupported_signed_coefficients", "scale": scale,
                "coefficients": [[k, format(v, "x")] for k, v in sorted(integral.items())]}
    nodes = list(u["nodes"])
    def emit(op, **fields):
        charge_work(1)
        nodes.append({"op": op, **fields})
        return len(nodes) - 1
    x = emit("var", index=0)
    q = emit("nat", value=0)
    # Horner construction: no explicit exponent-sized expansion tree.
    for k in reversed(range(degree + 2)):
        q = emit("mul", left=q, right=x)
        c = integral.get(k, 0)
        if c:
            q = emit("add", left=q, right=emit("nat", value=c))
    extended = nat.universe(1, nodes)
    cert = summation_certificate(extended, summand, q, scale)
    if cert["status"] != "telescoping" or not verify_summation(extended, summand, q, scale, cert):
        raise ArithmeticError("generated recurrence did not replay")
    return {"status": "conjecture", "universe": extended, "summand": summand,
            "closed_form": q, "scale": scale, "certificate": cert,
            "coefficients": [[k, format(v, "x")] for k, v in sorted(integral.items())]}


def _checked(memory, goal, strategy):
    """Replay only the exact requested Mathlib goal after admission."""
    claim = _contract(MATHLIB_PROFILE, goal)
    rid = memory.admit(goal, {"kind": "strategy", "strategy": strategy}, profile=MATHLIB_PROFILE)
    item = memory.replay(rid)
    if (item["record"]["graph"] != goal or item["record"]["profile"] != MATHLIB_PROFILE
            or item["evidence"].get("status") != "kernel_checked"
            or any(item["evidence"].get(k) != v for k, v in claim.items())):
        raise ValueError("algebraic replay mismatch")
    return {"status": "kernel_checked", "goal": claim["id"], "proof": rid}


def verify_analogy(memory, universe, left, right, carrier, *, work_cap, check_cap):
    """Separate finite allowance and fresh exact proof per concrete carrier."""
    with limit_discovery_cost(work_cap=work_cap, check_cap=check_cap) as allowance:
        try:
            charge_work(len(universe["nodes"]))
            # Use existing normal forms, not sampled equality.
            trace = _trace(universe)
            if any(type(i) is not int or not 0 <= i < len(trace) for i in (left, right)):
                raise ValueError("invalid identity roots")
            if trace[left] != trace[right]:
                result = {"status": "not_polynomial_identity"}
            else:
                certificate = certify(universe, left, right)
                if not verify(universe, left, right, certificate):
                    raise ValueError("identity certificate mismatch")
                result = _checked(memory, analogy_graph(universe, left, right, carrier), "ring")
        except ResourceLimitError:
            result = {"status": "deferred", "reason": "resource_limit"}
        except ReplayFailure as exc:
            result = {"status": "deferred" if exc.report.get("status") in ("deferred", "unavailable")
                      else "candidate_rejected"}
        usage = allowance.snapshot()
    return {**result, "carrier": carrier, "usage": usage}


def verify_generated_sum(memory, candidate, *, work_cap, check_cap):
    """Require a valid recurrence certificate and exact independent induction."""
    with limit_discovery_cost(work_cap=work_cap, check_cap=check_cap) as allowance:
        try:
            if candidate["status"] != "conjecture":
                raise ValueError("expected generated summation conjecture")
            u, p, q, scale, c = (candidate[k] for k in
                ("universe", "summand", "closed_form", "scale", "certificate"))
            charge_work(len(u["nodes"]))
            if c["status"] != "telescoping" or not verify_summation(u, p, q, scale, c):
                raise ValueError("invalid generated recurrence")
            result = _checked(memory, summation_graph(u, p, q, scale), "nat_sum_induction")
        except ResourceLimitError:
            result = {"status": "deferred", "reason": "resource_limit"}
        except ReplayFailure as exc:
            result = {"status": "deferred" if exc.report.get("status") in ("deferred", "unavailable")
                      else "candidate_rejected"}
        usage = allowance.snapshot()
    return {**result, "usage": usage}
