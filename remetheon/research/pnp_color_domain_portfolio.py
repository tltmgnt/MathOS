"""Preserve the old coloring probe, then bounded exact domain search."""
import time
from . import pnp_coloring_repair as tabu
from . import pnp_color_domain as domain
from remetheon.research import pnp_bucket_cdcl_portfolio as baseline
from remetheon.research import pnp_affine_projected_portfolio as fallback
from remetheon.research.pnp_structural_kernel import validate
from remetheon.research.pnp_unified_portfolio import fingerprint
from remetheon.research.pnp_evidence_scheduler import _limits

SCHEMA="mathos-pnp-color-domain-portfolio/1"


def eligible(n,f):
    if n<60 or not tabu.eligible(f):
        return False
    positive=[v for c in f if len(c)==3 for v in c]
    return len(positive)==n and len(set(positive))==n


def quota(total):
    return max(1,total//2),max(1,9*total//20)


def solve(n,clauses,policy,plan,*,total=100_000,seconds=5):
    _limits(total,seconds)
    f=validate(n,clauses)
    use=eligible(n,f)
    start=time.monotonic()
    a,d,fb,used,decision=None,None,None,0,"unknown"
    first,second=quota(total)
    if use:
        a=tabu.attempt(n,f,first,seconds/2)
        used,decision=a["work_steps"],a["decision"]
        left=seconds-(time.monotonic()-start)
        if decision=="unknown" and used<total and left>0:
            d=domain.attempt(n,f,min(second,total-used),min(seconds*.45,left))
            used+=d["work_steps"]
            decision=d["decision"]
    if decision=="unknown" and used<total:
        left=seconds-(time.monotonic()-start) if use else seconds
        if left>0:
            engine=fallback if use else baseline
            fb=engine.solve(n,f,policy,plan,total=total-used,seconds=left)
            used+=fb["work_steps"]
            decision=fb["decision"]
    r={"schema":SCHEMA,"input_sha256":fingerprint(n,f),
       "total_steps":total,"seconds":seconds,"eligible":use,
       "work_steps":used,"decision":decision,"tabu":a,"domain":d,"fallback":fb,
       "universal_obligation":"unresolved"}
    verify(n,f,policy,plan,r)
    return r


def verify(n,clauses,policy,plan,r):
    f=validate(n,clauses)
    total,seconds=r["total_steps"],r["seconds"]
    _limits(total,seconds)
    if (r["schema"]!=SCHEMA or r["input_sha256"]!=fingerprint(n,f)
            or r["eligible"] is not eligible(n,f)
            or r["universal_obligation"]!="unresolved"):
        raise ValueError("report binding")
    a,d,fb=r["tabu"],r["domain"],r["fallback"]
    used,decision=0,"unknown"
    first,second=quota(total)
    if r["eligible"]:
        if a is None:
            raise ValueError("missing tabu attempt")
        tabu.replay(n,f,a,first)
        used,decision=a["work_steps"],a["decision"]
        if d is not None:
            if decision!="unknown" or used>=total:
                raise ValueError("unexpected domain attempt")
            domain.replay(n,f,d,min(second,total-used))
            used+=d["work_steps"]
            decision=d["decision"]
        elif fb is not None:
            raise ValueError("missing domain stage before fallback")
    elif a is not None or d is not None:
        raise ValueError("unexpected coloring stage")
    if fb is not None:
        if (decision!="unknown" or fb["total_steps"]!=total-used
                or not 0<fb["seconds"]<=seconds
                or (not r["eligible"] and fb["seconds"]!=seconds)):
            raise ValueError("fallback allocation")
        engine=fallback if r["eligible"] else baseline
        engine.verify(n,f,policy,plan,fb)
        used+=fb["work_steps"]
        decision=fb["decision"]
    elif not r["eligible"]:
        raise ValueError("missing unchanged fallback")
    if (r["decision"]!=decision or type(r["work_steps"]) is not int
            or r["work_steps"]!=used or used>total):
        raise ValueError("conclusion or work mismatch")
    return True
