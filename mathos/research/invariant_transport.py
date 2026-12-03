"""Exact transport of polynomial first integrals across discrete systems.

If H(F(x))=G(H(x)) and P(G(y))=P(y), then P(H(x)) is invariant
under F. Transfer is explicit, potentially dimension-changing, and
verified independently. No arbitrary domain or semantic equivalence.
"""
from fractions import Fraction
import json

from remetheon.memory.theorem_memory import MATHLIB_PROFILE, ReplayFailure, _contract, _digest, _json
from remetheon.proof_analysis.research_cost import charge_work, limit_discovery_cost
from remetheon.proof_analysis.tga_engine import ResourceLimitError
from mathos.research import polynomial_conservation as conservation
from mathos.research.operator_algebra import _encode, _decode
from mathos.research.rational_operator_trace import _RationalGraph
from mathos.research.composed_operator_trace import bundle_graph


def bridge(domain, codomain, components):
    if (type(domain) is not int or domain<1 or type(codomain) is not int or codomain<1
            or type(components) is not list or len(components)!=codomain):
        raise ValueError("invalid bridge dimensions")
    for p in components:
        charge_work(len(p)+1)
        _decode(p,domain)
    return json.loads(_json({"version":"polynomial-bridge/v1","domain":domain,
                             "codomain":codomain,"components":components}))


def _compose(p,maps,n):
    result={}
    for m,c in p.items():
        conservation._add(result,conservation._monomial_image(m,maps,n),c)
    return result


def _inputs(target,source,morphism,source_integral):
    n,f=conservation._read(target)
    m,g=conservation._read(source)
    if _json(bridge(n,m,morphism["components"]))!=_json(morphism):
        raise ValueError("bridge does not match system dimensions")
    h=[_decode(p,n) for p in morphism["components"]]
    p,_=conservation._check(source,source_integral)
    for left,right in zip(h,g):
        if _compose(left,f,n)!=_compose(right,h,n):
            raise ValueError("bridge does not intertwine the two systems")
    q=_compose(p,h,n)
    # A constant term has no effect on conservation. Keep the removed
    # constant implicit in the deterministic translation, not user metadata.
    q.pop((0,)*n,None)
    if not q:
        raise ValueError("pullback is constant")
    transferred=conservation.candidate(target,_encode(q))
    conservation._check(target,transferred)
    return transferred,f,g,h


def transport(target,source,morphism,source_integral):
    transferred,*_=_inputs(target,source,morphism,source_integral)
    return {"version":"polynomial-invariant-transport/v1",
            "source":_digest(source),"target":_digest(target),
            "bridge":_digest(morphism),"source_integral":_digest(source_integral),
            "target_integral":transferred}


def _check(target,source,morphism,source_integral,item):
    expected=transport(target,source,morphism,source_integral)
    if _json(expected)!=_json(item):
        raise ValueError("transport certificate mismatch")
    return expected["target_integral"]


def verify(target,source,morphism,source_integral,item,*,work_cap):
    with limit_discovery_cost(work_cap=work_cap,check_cap=0) as allowance:
        try:
            transferred=_check(target,source,morphism,source_integral,item)
            result={"status":"transport_checked","assurance":"exact_polynomial_replay_not_kernel",
                    "certificate":_digest(item),"target_integral":transferred}
        except ResourceLimitError:
            result={"status":"deferred","reason":"resource_limit"}
        except (ValueError,TypeError,KeyError,IndexError,ArithmeticError,AttributeError) as exc:
            result={"status":"rejected","reason":str(exc)}
        usage=allowance.snapshot()
    return {**result,"usage":usage}


def _expression(graph,p,substituted):
    terms=[]
    for m,c in sorted(p.items()):
        term=graph.rational(c)
        for v,k in zip(substituted,m):
            while k:
                charge_work(1)
                if k&1:
                    term=graph.mul(term,v)
                k//=2
                if k:
                    v=graph.mul(v,v)
        terms.append(term)
    return graph.sum(terms)


def obligations(target,source,morphism,source_integral,item):
    """Source law, each unexpanded bridge equality, then target law."""
    transferred=_check(target,source,morphism,source_integral,item)
    _,f,g,h=_inputs(target,source,morphism,source_integral)
    graphs=[conservation._graph(source,source_integral)]
    for hi,gi in zip(h,g):
        arena=_RationalGraph(target["dimension"])
        fx=[arena.polynomial(p) for p in f]
        hx=[arena.polynomial(p) for p in h]
        graphs.append(arena.equality(_expression(arena,hi,fx),_expression(arena,gi,hx)))
    graphs.append(conservation._graph(target,transferred))
    return graphs


def prove(memory,target,source,morphism,source_integral,item,*,work_cap,check_cap):
    """Independently prove each exact obligation and bundle their dependencies.

    The bundle records source/bridge/target proofs; the target is proved
    by its own ring tactic, not by a formal implementation of pullback.
    No assertion that the decoder or transfer algorithm is kernel refined.
    """
    with limit_discovery_cost(work_cap=work_cap,check_cap=check_cap) as allowance:
        try:
            graphs=obligations(target,source,morphism,source_integral,item)
            ids=[]
            for graph in graphs:
                charge_work(1)
                recipe={"kind":"strategy","strategy":"rational_ring"}
                rid=memory.admit(graph,recipe,profile=MATHLIB_PROFILE)
                ids.append(rid)
            graph=bundle_graph(graphs)
            claim=_contract(MATHLIB_PROFILE,graph)
            recipe={"kind":"kernel_compose","rule":"ordered_conjunction","arguments":ids}
            rid=memory.admit(graph,recipe,profile=MATHLIB_PROFILE)
            checked=memory.replay(rid)
            if (checked["record"]["graph"]!=graph or checked["record"]["profile"]!=MATHLIB_PROFILE
                    or checked["record"]["recipe"]!=recipe
                    or checked["evidence"].get("status")!="kernel_checked"
                    or any(checked["evidence"].get(k)!=v for k,v in claim.items())):
                raise ValueError("transport proof bundle mismatch")
            result={"status":"kernel_checked_transport_bundle","proof":rid,"goal":claim["id"],
                    "source_proof":ids[0],"bridge_proofs":ids[1:-1],"target_proof":ids[-1],
                    "certificate":_digest(item)}
        except ResourceLimitError:
            result={"status":"deferred","reason":"resource_limit"}
        except ReplayFailure as exc:
            result={"status":"deferred","reason":"checker_"+str(exc.report.get("status","unknown")),
                    "diagnostic":exc.report.get("diagnostic","")}
        except (ValueError,TypeError,KeyError,IndexError,ArithmeticError,AttributeError) as exc:
            result={"status":"rejected","reason":str(exc)}
        usage=allowance.snapshot()
    return {**result,"usage":usage}
