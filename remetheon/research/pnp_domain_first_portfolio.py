"""Route-order and quota ablation with verified domain SAT witnesses."""
import time
from . import pnp_color_domain as domain
from . import pnp_color_domain_portfolio as baseline
from remetheon.research import pnp_bucket_cdcl_portfolio as fallback
from remetheon.research.pnp_structural_kernel import validate
from remetheon.research.pnp_unified_portfolio import fingerprint
from remetheon.research.pnp_evidence_scheduler import _limits

SCHEMA="mathos-pnp-domain-first/1"
MODES=("domain_first_45","candidate")


def quota(mode,total,seconds):
    if mode not in MODES:
        raise ValueError("unknown route mode")
    pct=45 if mode=="domain_first_45" else 90
    return max(1,pct*total//100),pct*seconds/100


def solve(n,clauses,policy,plan,*,total=100_000,seconds=5,mode="candidate"):
    _limits(total,seconds)
    f=validate(n,clauses)
    use=baseline.eligible(n,f)
    cap,probe_seconds=quota(mode,total,seconds)
    start=time.monotonic()
    a,fb,used,decision=None,None,0,"unknown"
    if use:
        a=domain.attempt(n,f,cap,probe_seconds)
        used,decision=a["work_steps"],a["decision"]
    if decision=="unknown" and used<total:
        left=seconds-(time.monotonic()-start) if use else seconds
        if left>0:
            # Avoid repeating the domain search after exhaustion.
            engine=fallback if use else baseline
            fb=engine.solve(n,f,policy,plan,total=total-used,seconds=left)
            used+=fb["work_steps"]
            decision=fb["decision"]
    r={"schema":SCHEMA,"input_sha256":fingerprint(n,f),"mode":mode,
       "total_steps":total,"seconds":seconds,"eligible":use,
       "work_steps":used,"decision":decision,"domain":a,"fallback":fb,
       "universal_obligation":"unresolved"}
    verify(n,f,policy,plan,r,mode=mode)
    return r


def verify(n,clauses,policy,plan,r,*,mode="candidate"):
    f=validate(n,clauses)
    total,seconds=r["total_steps"],r["seconds"]
    _limits(total,seconds)
    cap,_=quota(mode,total,seconds)
    if (r["schema"]!=SCHEMA or r["input_sha256"]!=fingerprint(n,f)
            or r["mode"]!=mode or r["eligible"] is not baseline.eligible(n,f)
            or r["universal_obligation"]!="unresolved"):
        raise ValueError("report binding")
    a,fb=r["domain"],r["fallback"]
    used,decision=0,"unknown"
    if r["eligible"]:
        if a is None:
            raise ValueError("missing domain stage")
        domain.replay(n,f,a,cap)
        used,decision=a["work_steps"],a["decision"]
    elif a is not None:
        raise ValueError("unexpected domain stage")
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
