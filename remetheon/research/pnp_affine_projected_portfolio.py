"""Projected CDCL probe, preserving the frozen XOR portfolio as fallback."""
import time
from remetheon.research import pnp_affine_projected as projected
from remetheon.research import pnp_xor_portfolio as baseline
from remetheon.research.pnp_hall_certificate import eligible as hall_eligible
from remetheon.research.pnp_structural_kernel import validate
from remetheon.research.pnp_unified_portfolio import fingerprint
from remetheon.research.pnp_evidence_scheduler import _limits

SCHEMA="mathos-pnp-affine-projected-portfolio/1"


def eligible(f):
    return (len({abs(x) for c in f for x in c})>16
            and projected.eligible(f) and not hall_eligible(f))


def solve(n,clauses,policy,plan,*,total=100_000,seconds=5):
    _limits(total,seconds)
    f=validate(n,clauses)
    use=eligible(f)
    start=time.monotonic()
    a,fb,used,decision=None,None,0,"unknown"
    if use:
        a=projected.attempt(n,f,max(1,total*2//5),seconds*2/5)
        used,decision=a["work_steps"],a["decision"]
    if decision=="unknown" and used<total:
        left=seconds-(time.monotonic()-start) if use else seconds
        if left>0:
            fb=baseline.solve(n,f,policy,plan,total=total-used,seconds=left)
            used+=fb["work_steps"]
            decision=fb["decision"]
    r={"schema":SCHEMA,"input_sha256":fingerprint(n,f),
       "total_steps":total,"seconds":seconds,"eligible":use,
       "work_steps":used,"decision":decision,"projected":a,"fallback":fb,
       "universal_obligation":"unresolved"}
    verify(n,f,policy,plan,r)
    return r


def verify(n,clauses,policy,plan,r):
    f=validate(n,clauses)
    total,seconds=r["total_steps"],r["seconds"]
    _limits(total,seconds)
    if (r["schema"]!=SCHEMA or r["input_sha256"]!=fingerprint(n,f)
            or r["eligible"] is not eligible(f) or r["universal_obligation"]!="unresolved"):
        raise ValueError("report binding")
    a,fb=r["projected"],r["fallback"]
    used,decision=0,"unknown"
    if r["eligible"]:
        if a is None:
            raise ValueError("missing projection attempt")
        projected.replay(n,f,a,max(1,total*2//5))
        used,decision=a["work_steps"],a["decision"]
    elif a is not None:
        raise ValueError("unexpected projection attempt")
    if fb is not None:
        if (decision!="unknown" or fb["total_steps"]!=total-used
                or not 0<fb["seconds"]<=seconds
                or (not r["eligible"] and fb["seconds"]!=seconds)):
            raise ValueError("fallback allocation")
        baseline.verify(n,f,policy,plan,fb)
        used+=fb["work_steps"]
        decision=fb["decision"]
    elif not r["eligible"]:
        raise ValueError("missing unchanged fallback")
    if (r["decision"]!=decision or type(r["work_steps"]) is not int
            or r["work_steps"]!=used or used>total):
        raise ValueError("conclusion or work mismatch")
    return True
