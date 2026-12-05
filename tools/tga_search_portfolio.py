"""Research-only bounded search portfolio, not a production solver fallback.

Replay the exact same comparison inputs; never accept a solver's raw verdict.
No changes to the default coverage verifier, no automatic dependency approval.
"""
import argparse
import hashlib
import importlib.metadata
import json
from pathlib import Path
import time

from tools import tga_comparative_benchmark as b
from tools import tga_improvement_agent as agent
from tools import tga_dual_certificate as c
from tools import tga_independent_rup_audit as rup

ROOT=agent.ROOT
FIRST_LIMITS=c.Limits(max_work=250_000)
MAX_BASELINE_BYTES=32*1024*1024


def require(ok,message):
    if not ok:
        raise ValueError(message)


def read_baseline(folder,current,campaign):
    names={"cases.jsonl","summary.json","SHA256SUMS"}
    require(folder.is_dir() and not folder.is_symlink(),"baseline directory")
    paths=list(folder.iterdir())
    require({p.name for p in paths}==names and all(p.is_file() and not p.is_symlink() for p in paths),
            "baseline artifact shape")
    require(sum(p.stat().st_size for p in paths)<=MAX_BASELINE_BYTES,"baseline byte cap")
    manifest={}
    for line in (folder/"SHA256SUMS").read_text(encoding="ascii").splitlines():
        digest,name=line.split("  ")
        require(name not in manifest and name in names-{"SHA256SUMS"},"baseline manifest")
        manifest[name]=digest
    require(set(manifest)==names-{"SHA256SUMS"},"baseline manifest coverage")
    for name,digest in manifest.items():
        require(hashlib.sha256((folder/name).read_bytes()).hexdigest()==digest,"baseline hash")
    summary=json.loads((folder/"summary.json").read_text())
    require(summary["schema"]=="remetheon.tga.coverage-comparison/1"
            and summary["subject"]==current and summary["campaign_sha256"]==campaign["sha256"],
            "baseline subject/campaign mismatch")
    rows=[json.loads(line) for line in (folder/"cases.jsonl").read_text().splitlines()]
    require(len(rows)==summary["case_count"]==1040 and b.summarize(rows)==summary["groups"],
            "baseline report mismatch")
    keyed={(row["case"],row["group"]):row for row in rows}
    require(len(keyed)==len(rows),"duplicate baseline input")
    return keyed,hashlib.sha256((folder/"SHA256SUMS").read_bytes()).hexdigest()


def portfolio(n,clauses,*,limits=FIRST_LIMITS):
    first=b.candidate(n,clauses,limits=limits)
    require(type(first["verified"]) is bool,"invalid first-stage status")
    if first["verified"]:
        return {"stage":"TGA","first":first,"final":first}
    # The existing candidate raises on invalid certificates, rather than
    # returning an unverified result. Only its explicit resource exits can
    # reach this path; other inconsistent statuses are hard failures.
    require(first.get("reason") in ("verification work limit","coverage branch limit",
                                    "checker work limit","event limit"),
            "unclassified first-stage failure")
    second=b.comparator(n,clauses)
    require(type(second["verified"]) is bool,"invalid fallback status")
    result={"stage":"GLUCOSE4","first":first,"final":second}
    if second["verified"] and second["decision"]=="UNSAT":
        # Second independent, bounded proof replay is mandatory for UNSAT
        # fallback credit. Invalid proofs and replay exhaustion fail the run.
        result["independent_rup_replay"]=rup.replay(n,[list(row) for row in clauses],
                                                  second["certificate"]["certificate"])
    return result


def evaluate(fixture,prior):
    name,group,n,clauses,expected,metadata=fixture
    cnf=[list(row) for row in clauses]
    require(prior["case"]==name and prior["group"]==group and prior["n"]==n
            and prior["clauses"]==cnf and prior["cnf_sha256"]==c.digest(cnf)
            and prior["expected"]==expected and all(prior[k]==v for k,v in metadata.items()),
            "baseline input mismatch")
    start=time.perf_counter_ns()
    result=portfolio(n,cnf)
    elapsed=time.perf_counter_ns()-start
    final=result["final"]
    require(not final["verified"] or final["decision"]==expected,"verified portfolio disagreement")
    return {"case":name,"group":group,"n":n,"clauses":cnf,"cnf_sha256":c.digest(cnf),
            "expected":expected,"baseline_verified":prior["candidate"]["verified"],
            "baseline_decision":prior["candidate"]["decision"],
            "baseline_glucose_verified":prior["glucose4"]["verified"],
            "baseline_search_ns":prior["candidate"]["search_ns"],
            "baseline_verification_ns":prior["candidate"].get("verification_ns",0),
            "portfolio":result,"portfolio_elapsed_ns":elapsed,**metadata}


def summarize(rows):
    groups={}
    for group in sorted({r["group"] for r in rows}):
        selected=[r for r in rows if r["group"]==group]
        final=[r["portfolio"]["final"] for r in selected]
        groups[group]={"cases":len(selected),
            "baseline_verified":sum(r["baseline_verified"] for r in selected),
            "portfolio_verified":sum(r["verified"] for r in final),
            "verified_sat":sum(r["verified"] and r["decision"]=="SAT" for r in final),
            "verified_unsat":sum(r["verified"] and r["decision"]=="UNSAT" for r in final),
            "fallback_attempts":sum(r["portfolio"]["stage"]=="GLUCOSE4" for r in selected),
            "recovered":sum(not r["baseline_verified"] and r["portfolio"]["final"]["verified"] for r in selected),
            "regressions":sum(r["baseline_verified"] and not r["portfolio"]["final"]["verified"] for r in selected),
            "baseline_total_ns":sum(r["baseline_search_ns"]+r["baseline_verification_ns"] for r in selected),
            "portfolio_total_ns":sum(r["portfolio_elapsed_ns"] for r in selected)}
    return groups


def run(corpus,baseline,output):
    current=agent.subject()
    require(importlib.metadata.version("python-sat")=="1.8.dev24","comparator version")
    output=output.resolve()
    require(output.is_relative_to(ROOT/"artifacts"),"output path")
    output.mkdir(parents=True,exist_ok=False)
    rows=[]
    try:
        campaign=agent.campaign(current)
        require(campaign["body"]["status"]=="AUTOMATED_PROFILE_COMPLETE"
                and campaign["sha256"]==c.digest(campaign["body"]),"campaign incomplete")
        prior,manifest=read_baseline(baseline,current,campaign)
        fixtures=list(b.inputs(campaign["body"]["results"],corpus))
        require(len(fixtures)==1040 and {(x[0],x[1]) for x in fixtures}==set(prior),
                "same-case coverage")
        with (output/"cases.jsonl").open("w",encoding="utf-8") as stream:
            for fixture in fixtures:
                row=evaluate(fixture,prior[(fixture[0],fixture[1])])
                rows.append(row)
                stream.write(json.dumps(row,sort_keys=True,allow_nan=False)+"\n")
                stream.flush()
        require(agent.subject()==current,"source changed")
        groups=summarize(rows)
        summary={"schema":"remetheon.tga.search-portfolio/1","subject":current,
            "campaign_sha256":campaign["sha256"],"baseline_manifest_sha256":manifest,
            "case_count":len(rows),"groups":groups,"first_stage_limits":vars(FIRST_LIMITS),
            "fallback_conflict_limit":b.GLUCOSE_CONFLICT_LIMIT,"fallback_proof_limits":b.PROOF_LIMITS,
            "first_checker_work_limit":b.search.MAX_WORK,
            "recovered":sum(v["recovered"] for v in groups.values()),
            "regressions":sum(v["regressions"] for v in groups.values()),
            "scope":"research-only portfolio on reused comparison inputs",
            "same_resource_budget":False,"new_independent_dataset":False,
            "production_fallback_authorized":False,"perfect_rating_earned":False,
            "release_disposition":"HOLD"}
        (output/"summary.json").write_text(json.dumps(summary,sort_keys=True,indent=2)+"\n")
        print(json.dumps(summary,sort_keys=True))
    except Exception as exc:
        (output/"incomplete.json").write_text(json.dumps({"subject":current,"completed":len(rows),
            "error_type":type(exc).__name__,"diagnostic":str(exc)[:1000],"release_disposition":"HOLD"})+"\n")
        raise
    finally:
        (output/"SHA256SUMS").write_text("".join(hashlib.sha256(p.read_bytes()).hexdigest()+"  "+p.name+"\n"
            for p in sorted(output.iterdir()) if p.name!="SHA256SUMS"))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--corpus",type=Path,required=True)
    p.add_argument("--baseline",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    args=p.parse_args()
    run(args.corpus,args.baseline,args.output)
