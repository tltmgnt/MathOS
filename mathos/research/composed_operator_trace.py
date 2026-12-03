"""Dependency-bound composition of exact operator trace obligations.

The balanced conjunction records all individual arithmetic statements.
It is not a proof that the Python translator is a correct formal
representation of sparse polynomials or a proof of ideal completeness.
"""
from remetheon.memory.theorem_memory import (
    MATHLIB_PROFILE, ReplayFailure, _append, _contract, _digest,
)
from remetheon.proof_analysis.research_cost import charge_work, limit_discovery_cost
from remetheon.proof_analysis.tga_engine import ResourceLimitError


def bundle_graph(graphs):
    """Build an ordered balanced conjunction of closed exact graphs."""
    if not graphs:
        raise ValueError("nonempty obligation bundle required")
    nodes, roots = [], []
    for graph in graphs:
        charge_work(len(graph["nodes"]))
        _contract(MATHLIB_PROFILE, graph)
        roots.append(_append(nodes, graph))
    while len(roots)>1:
        nxt=[]
        for i in range(0,len(roots),2):
            charge_work(1)
            if i+1==len(roots):
                nxt.append(roots[i])
            else:
                nodes.append({"op":"and","left":roots[i],"right":roots[i+1]})
                nxt.append(len(nodes)-1)
        roots=nxt
    result={"nodes":nodes,"root":roots[0]}
    _contract(MATHLIB_PROFILE,result)
    return result


def bundle_proof(graph,arguments,names,bodies):
    """Reconstruct exact conjunction from replayed dependency declarations."""
    expected=bundle_graph([bodies[r]["graph"] for r in arguments])
    if graph!=expected:
        raise ValueError("bundle targets a different exact conjunction")
    terms=[names[r] for r in arguments]
    while len(terms)>1:
        nxt=[]
        for i in range(0,len(terms),2):
            charge_work(1)
            nxt.append(terms[i] if i+1==len(terms) else
                       "(And.intro "+terms[i]+" "+terms[i+1]+")")
        terms=nxt
    return "exact "+terms[0]


def compose_trace(research,*,work_cap,check_cap):
    """Admit and freshly replay the complete trace conjunction.

    The trace, expected leaf order and exact source records are checked
    before constructing the recipe. A durable theorem record serves as
    the admission checkpoint; an interrupted replay need not readmit it.
    Each fresh bundle replay rechecks its complete dependency closure.
    The caller must grant enough checks for one atomic replay.
    """
    memory=research.memory
    with limit_discovery_cost(work_cap=work_cap,check_cap=check_cap) as allowance:
        try:
            count=research._validate()
            state,_=research._load()
            arguments=state["completed"]
            if len(arguments)!=count or state["pending"] is not None:
                raise ValueError("trace obligations incomplete")
            graphs=[]
            for i,rid in enumerate(arguments):
                charge_work(1)
                expected=research._goal(i)["graph"]
                body=memory._load(rid)
                if body["graph"]!=expected or body["profile"]!=MATHLIB_PROFILE:
                    raise ValueError("trace dependency targets a different obligation")
                graphs.append(expected)
            graph=bundle_graph(graphs)
            claim=_contract(MATHLIB_PROFILE,graph)
            recipe={"kind":"kernel_compose","rule":"ordered_conjunction",
                    "arguments":arguments}
            dependencies=list(dict.fromkeys(arguments))
            body={"version":"theorem-memory/v1","profile":MATHLIB_PROFILE,
                  "graph":graph,"recipe":recipe,"dependencies":dependencies}
            expected_id=_digest(body)
            present=memory.db.execute("SELECT 1 FROM theorem_record WHERE id=?",
                                      (expected_id,)).fetchone()
            if not present:
                rid=memory.admit(graph,recipe,profile=MATHLIB_PROFILE)
                if rid!=expected_id:
                    raise ValueError("bundle record identity mismatch")
            item=memory.replay(expected_id)
            if (item["record"]!=body or item["evidence"].get("status")!="kernel_checked"
                    or any(item["evidence"].get(k)!=v for k,v in claim.items())):
                raise ValueError("bundle replay mismatch")
            result={"status":"kernel_checked_bundle","proof":expected_id,
                    "goal":claim["id"],"trace":_digest(research.trace),
                    "obligation_count":count,"dependencies":dependencies}
        except ResourceLimitError:
            result={"status":"deferred","reason":"resource_limit"}
        except ReplayFailure as exc:
            result={"status":"deferred","reason":"checker_"+exc.report.get("status","unknown")}
        except ValueError:
            result={"status":"deferred","reason":"incomplete_or_invalid_trace"}
        usage=allowance.snapshot()
    return {**result,"usage":usage}
