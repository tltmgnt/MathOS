"""Independent executable transition contracts and exact quotient-equation goals.

A division step is checked on local decoded state before it is committed.
The kernel equation is a separate exact universal identity after clearing
rational denominators. Neither is a formal refinement of the Python
implementation to Lean's abstract completeness theorem.
"""
from fractions import Fraction
from math import lcm

from remetheon.memory.theorem_memory import MATHLIB_PROFILE, ReplayFailure, _contract
from remetheon.proof_analysis.research_cost import charge_work, limit_discovery_cost
from remetheon.proof_analysis.tga_engine import ResourceLimitError
from mathos.research import nat_conjectures as nat
from mathos.research.higher_difference import _add_scaled
from mathos.research.operator_algebra import _decode, _key
from mathos.research.operator_ideal import _basis, verify_reduction


def _difference(new, old):
    return _add_scaled(dict(new), old, -1)


def verify_transition(basis, before, after):
    """Check a leading-term reduction or irreducible remainder move.

    before/after are (pending, quotients, remainder) decoded rational
    dictionaries. The caller supplies the independently validated basis.
    The test is separate from the implementation of the transition.
    """
    u, q, r = before
    v, t, s = after
    if not u or len(q) != len(basis) or len(t) != len(basis):
        return False
    lead = max(u, key=_key)
    coefficient = u[lead]
    charge_work(1)
    if v and _key(max(v, key=_key)) >= _key(lead):
        return False
    changes = []
    for i, (old, new) in enumerate(zip(q, t)):
        charge_work(1)
        delta = _difference(new, old)
        if delta:
            changes.append((i, delta))
    dr = _difference(s, r)
    removed = _difference(u, v)
    if not changes:
        if dr != {lead: coefficient} or removed != dr:
            return False
        for g in basis:
            gl = max(g, key=_key)
            charge_work(len(lead))
            if all(a <= b for a,b in zip(gl,lead)):
                return False
        return True
    if dr or len(changes) != 1:
        return False
    index, delta = changes[0]
    if len(delta) != 1:
        return False
    shift, factor = next(iter(delta.items()))
    if len(shift) != len(lead) or any(a < 0 for a in shift):
        return False
    g = basis[index]
    gl = max(g, key=_key)
    if tuple(a+b for a,b in zip(shift,gl)) != lead or factor*g[gl] != coefficient:
        return False
    product = {}
    for m,c in g.items():
        charge_work(1+len(m))
        product[tuple(a+b for a,b in zip(shift,m))] = c*factor
    return removed == product


def quotient_graph(problem, certificate, witness):
    """Formal goal for the exact rational quotient/remainder equation.

    For F = sum_i Q_i G_i + R, clear all coefficient denominators
    by a positive common scale. Translate negative contributions to the
    opposite side of a universally quantified Nat equality. Keep each
    quotient-generator product explicit rather than pre-normalizing
    both sides to identical coefficient dictionaries.
    """
    if not verify_reduction(problem, certificate, witness):
        raise ValueError("invalid reduction witness")
    d = problem["variables"]
    source = _decode(witness["operator"], d)
    remainder = _decode(witness["remainder"], d)
    basis = _basis(problem, certificate)
    quotients = [_decode(q,d) for q in witness["quotients"]]
    scale = 1
    for poly in (source,remainder,*quotients):
        for c in poly.values():
            charge_work(1)
            scale = lcm(scale,c.denominator)
    nodes = []
    def emit(op, **kw):
        charge_work(1)
        nodes.append({"op":op,**kw})
        return len(nodes)-1
    def num(n):
        return emit("nat",value=n)
    def mul(a,b):
        return emit("mul",left=a,right=b)
    variables = [emit("var",index=i) for i in range(d)]
    def monomial(m):
        result = num(1)
        for x,k in zip(variables,m):
            while k:
                charge_work(1)
                if k%2:
                    result = mul(result,x)
                k//=2
                if k:
                    x=mul(x,x)
        return result
    pos,neg=[],[]
    def push(c,term):
        if not c:
            return
        if c.denominator != 1:
            raise ValueError("nonintegral scaled coefficient")
        (pos if c>0 else neg).append(mul(num(abs(c.numerator)),term))
    for m,c in sorted(source.items()):
        push(scale*c,monomial(m))
    for m,c in sorted(remainder.items()):
        push(-scale*c,monomial(m))
    for q,g in zip(quotients,basis):
        for m,c in sorted(q.items()):
            for n,b in sorted(g.items()):
                push(-scale*c*b,mul(monomial(m),monomial(n)))
    def total(terms):
        while len(terms)>1:
            terms=[emit("add",left=terms[i],right=terms[i+1])
                   if i+1<len(terms) else terms[i] for i in range(0,len(terms),2)]
        return terms[0] if terms else num(0)
    left,right=total(pos),total(neg)
    u=nat.universe(d,nodes)
    g=nat.graph(u,nat.law(u,["eq",left,right]),profile=MATHLIB_PROFILE)
    for n in g["nodes"]:
        if n["op"]=="const" and n["name"] in ("Nat.add","Nat.mul"):
            n["name"]={"Nat.add":"HAdd.hAdd","Nat.mul":"HMul.hMul"}[n["name"]]
    _contract(MATHLIB_PROFILE,g)
    return g


def prove_quotient(memory,problem,certificate,witness,*,work_cap,check_cap):
    """Independently establish the cleared quotient identity, not completeness."""
    with limit_discovery_cost(work_cap=work_cap,check_cap=check_cap) as allowance:
        try:
            goal=quotient_graph(problem,certificate,witness)
            claim=_contract(MATHLIB_PROFILE,goal)
            rid=memory.admit(goal,{"kind":"strategy","strategy":"ring"},profile=MATHLIB_PROFILE)
            item=memory.replay(rid)
            if (item["record"]["graph"]!=goal or item["record"]["profile"]!=MATHLIB_PROFILE
                    or item["evidence"].get("status")!="kernel_checked"
                    or any(item["evidence"].get(k)!=v for k,v in claim.items())):
                raise ValueError("quotient identity replay mismatch")
            result={"status":"kernel_checked","goal":claim["id"],"proof":rid}
        except ResourceLimitError:
            result={"status":"deferred","reason":"resource_limit"}
        except ReplayFailure as exc:
            result={"status":"deferred","reason":"checker_"+exc.report.get("status","unknown")}
        usage=allowance.snapshot()
    return {**result,"usage":usage}
