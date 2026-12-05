"""Conservative sparse large-CNF SAT probe, with full previous fallback."""
import time
from . import pnp_focused_sat as focused
from . import pnp_domain_first_portfolio as baseline
from remetheon.research.pnp_xor_subsystem import eligible as xor_eligible
from remetheon.research.pnp_structural_kernel import validate
from remetheon.research.pnp_unified_portfolio import fingerprint
from remetheon.research.pnp_evidence_scheduler import _limits

SCHEMA="mathos-pnp-focused-sat-portfolio/1"
MODES=("fixed_seed_control","candidate")


def eligible(n,f):
    active={abs(x) for c in f for x in c}
    return (128<=n<=256 and len(active)==n
            and 14*n<=5*len(f)<=20*n
            and all(len(c) in (2,3) for c in f)
            and not xor_eligible(f)
            and not baseline.baseline.eligible(n,f))


def quota(total,seconds):
    return max(1,65*total//100),.65*seconds


def seed_for(mode):
    if mode not in MODES:
        raise ValueError("unknown mode")
    return 7 if mode=="candidate" else 192914


def solve(n,clauses,policy,plan,*,total=100_000,seconds=5,mode="candidate"):
    _limits(total,seconds)
    f=validate(n,clauses)
    seed=seed_for(mode)
    cap,probe_seconds=quota(total,seconds)
    use=eligible(n,f)
    start=time.monotonic()
    a,fb,used,decision=None,None,0,"unknown"
    if use:
        a=focused.attempt(n,f,cap,probe_seconds,seed=seed)
        used,decision=a["work_steps"],a["decision"]
    if decision=="unknown" and used<total:
        left=seconds-(time.monotonic()-start) if use else seconds
        if left>0:
            fb=baseline.solve(n,f,policy,plan,total=total-used,seconds=left)
            used+=fb["work_steps"]
            decision=fb["decision"]
    r={"schema":SCHEMA,"input_sha256":fingerprint(n,f),"mode":mode,
       "total_steps":total,"seconds":seconds,"eligible":use,
       "work_steps":used,"decision":decision,"focused":a,"fallback":fb,
       "universal_obligation":"unresolved"}
    verify(n,f,policy,plan,r,mode=mode)
    return r


def verify(n,clauses,policy,plan,r,*,mode="candidate"):
    f=validate(n,clauses)
    total,seconds=r["total_steps"],r["seconds"]
    _limits(total,seconds)
    seed=seed_for(mode)
    cap,_=quota(total,seconds)
    if (r["schema"]!=SCHEMA or r["input_sha256"]!=fingerprint(n,f)
            or r["mode"]!=mode or r["eligible"] is not eligible(n,f)
            or r["universal_obligation"]!="unresolved"):
        raise ValueError("report binding")
    a,fb=r["focused"],r["fallback"]
    used,decision=0,"unknown"
    if r["eligible"]:
        if a is None:
            raise ValueError("missing focused attempt")
        focused.replay(n,f,a,cap,seed=seed)
        used,decision=a["work_steps"],a["decision"]
    elif a is not None:
        raise ValueError("unexpected focused attempt")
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
