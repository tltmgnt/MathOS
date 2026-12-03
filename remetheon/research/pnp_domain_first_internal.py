"""Exact archived paired preservation check for domain-first portfolio."""
import argparse
import json
from pathlib import Path
from . import pnp_domain_first_portfolio as candidate
from . import pnp_color_domain_portfolio as baseline
from remetheon.research.pnp_native_xor_frontier import manifest as archived_manifest,reference
from .pnp_domain_first_controls import controls


def manifest():
    return archived_manifest()+controls()
from remetheon.research.pnp_failure_synthesis import audit as audit_v13
from remetheon.research.pnp_evidence_benchmark import digest
from remetheon.research.pnp_evidence_scheduler import train
from remetheon.research.pnp_outcome_engine import checkpoint

TOTAL,SECONDS=100_000,5


def run(source,scheduler,failures,path):
    audit_v13(source,scheduler,failures)
    policy,plan=train(source),failures["selected_plan"]
    rows=[]
    for c in manifest():
        n,f=c["n"],c["clauses"]
        a=baseline.solve(n,f,policy,plan,total=TOTAL,seconds=SECONDS)
        b=candidate.solve(n,f,policy,plan,total=TOTAL,seconds=SECONDS)
        rows.append({"case":c,"baseline":a,"candidate":b})
    r={"upstream":[digest(x) for x in (source,scheduler,failures)],"rows":rows}
    checkpoint(path,r)
    return r


def audit(source,scheduler,failures,r):
    audit_v13(source,scheduler,failures)
    policy,plan=train(source),failures["selected_plan"]
    cases=manifest()
    if len(cases)!=198 or len(r["rows"])!=len(cases) or r["upstream"]!=[digest(x) for x in (source,scheduler,failures)]:
        raise ValueError("archived manifest mismatch")
    counts={"baseline":0,"candidate":0,"eligible":0,"controls_baseline":0,"controls_candidate":0,"controls_losses":0}
    for c,row in zip(cases,r["rows"]):
        if c!=row["case"]:
            raise ValueError("case mismatch")
        n,f=c["n"],c["clauses"]
        for k,engine in (("baseline",baseline),("candidate",candidate)):
            p=row[k]
            if (p["total_steps"],p["seconds"])!=(TOTAL,SECONDS):
                raise ValueError("unequal budget")
            engine.verify(n,f,policy,plan,p)
            control=c["kind"]=="domain_control"
            expected=c["expected"] if control else reference(c)
            if p["decision"]!="unknown" and (p["decision"]=="sat")!=expected:
                raise ValueError("reference disagreement")
            if control:
                counts["controls_"+k]+=p["decision"]!="unknown"
            else:
                if p["decision"]=="unknown":
                    raise ValueError("archived decision loss")
                counts[k]+=1
        if c["kind"]=="domain_control" and row["baseline"]["decision"]!="unknown" and row["candidate"]["decision"]=="unknown":
            counts["controls_losses"]+=1
        counts["eligible"]+=row["candidate"]["eligible"]
    if counts["controls_losses"]:
        raise ValueError("eligible adversarial paired loss")
    return counts


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("benchmark","scheduler","failures"):
        p.add_argument("--"+name,type=Path,required=True)
    mode=p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--checkpoint",type=Path)
    mode.add_argument("--audit",type=Path)
    a=p.parse_args()
    paths=[a.benchmark,a.scheduler,a.failures]
    def read(p):
        if p.stat().st_size>128_000_000:
            raise ValueError("report size cap")
        return json.loads(p.read_text(encoding="utf-8"))
    up=[read(p) for p in paths]
    if a.checkpoint:
        if a.checkpoint.resolve() in {p.resolve() for p in paths}:
            raise ValueError("cannot overwrite upstream")
        r=run(*up,a.checkpoint)
    else:
        r=read(a.audit)
    print(json.dumps(audit(*up,r),sort_keys=True))


if __name__=="__main__":
    main()
