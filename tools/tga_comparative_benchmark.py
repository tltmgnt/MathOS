"""Coverage-search comparison; no new claims about mathematical routes.

Two strata: retained TGA/stress formulas, and an existing frozen external
SATLIB manifest. Results are credited only after certificate validation.
Solver counters are implementation-specific and not equal-budget metrics.
"""
import argparse
import hashlib
import importlib.metadata
import json
from pathlib import Path
import platform
import time

from tools import tga_improvement_agent as agent
from tools import tga_dual_certificate as c
from tools import tga_search_certificate as search
from remetheon.research import pnp_external_satlib as external
from remetheon.research.pnp_structural_kernel import Budget as ProofBudget, Exhausted

ROOT=agent.ROOT
CANDIDATE_LIMITS=c.Limits()
PROOF_LIMITS={"seconds":10.0,"max_steps":20_000_000,"max_cells":1_000_000}
GLUCOSE_CONFLICT_LIMIT=100_000


def require(ok,message):
    if not ok:
        raise ValueError(message)


def candidate(n,clauses,*,limits=None):
    search.validate(clauses,n)
    budget=c.Budget(CANDIDATE_LIMITS if limits is None else limits)
    trace=[]
    start=time.perf_counter_ns()
    result={"decision":"UNKNOWN","verified":False}
    try:
        witness=c.uncovered_assignment(clauses,n,budget,transcript=trace)
    except c.VerificationLimitError as exc:
        result["reason"]=str(exc)
    else:
        result.update(decision="UNSAT" if witness is None else "SAT",
                      certificate={"schema":"remetheon.tga.search-certificate/1",
                      "cnf_sha256":c.digest(clauses),"n":n,
                      "verdict":"UNSAT" if witness is None else "SAT",
                      "evidence":trace if witness is None else witness})
    result["search_ns"]=time.perf_counter_ns()-start
    result["work_units"]=budget.work
    result["branches"]=budget.branches
    if "certificate" in result:
        start=time.perf_counter_ns()
        try:
            result["verification"]=search.check_certificate(clauses,n,result["certificate"])
            result["verified"]=True
        except search.CertificateLimit as exc:
            result["reason"]=str(exc)
        result["verification_ns"]=time.perf_counter_ns()-start
    return result


def comparator(n,clauses):
    from pysat.solvers import Glucose4
    start=time.perf_counter_ns()
    with Glucose4(bootstrap_with=clauses,with_proof=True) as solver:
        solver.conf_budget(GLUCOSE_CONFLICT_LIMIT)
        verdict=solver.solve_limited(expect_interrupt=True)
        stats=solver.accum_stats()
        if verdict is True:
            model={abs(lit):lit>0 for lit in (solver.get_model() or [])}
            raw={"decision":"sat","certificate":[model.get(i,False) for i in range(1,n+1)]}
        elif verdict is False:
            raw={"decision":"unsat","certificate":solver.get_proof() or []}
        else:
            raw=None
    result={"decision":"UNKNOWN" if raw is None else raw["decision"].upper(),
            "verified":False,"stats":stats,"search_ns":time.perf_counter_ns()-start}
    if raw is not None:
        result["certificate"]=raw
        b=ProofBudget(**PROOF_LIMITS)
        start=time.perf_counter_ns()
        try:
            require(external.verify_external(n,clauses,raw,b) is True,"comparator proof rejected")
            result["verified"]=True
        except Exhausted as exc:
            result["reason"]=str(exc)
        result["verification_ns"]=time.perf_counter_ns()-start
        result["verification_work_units"]=b.steps
    else:
        result["reason"]="solver returned no decision under conflict budget"
    return result


def evaluate(name,group,n,clauses,expected,**metadata):
    clauses=[list(row) for row in clauses]
    first=candidate(n,clauses)
    second=comparator(n,clauses)
    for result in (first,second):
        require(not result["verified"] or result["decision"]==expected,
                "verified result disagrees with reference: "+name)
    require(not (first["verified"] and second["verified"]) or
            first["decision"]==second["decision"],"verified disagreement")
    return {"case":name,"group":group,"n":n,"clauses":clauses,
            "cnf_sha256":c.digest(clauses),"expected":expected,
            "candidate":first,"glucose4":second,**metadata}


def inputs(results,corpus):
    mapping={(r["case"],r["variant"]):(r["clauses"],len(r["leaves"]),bool(r["uncovered_count"]))
             for r in results["encoding"]["cases"]}
    seen=set()
    for row in results["search"]["cases"]:
        key=(row["case"],row["variant"])
        require(key not in seen,"duplicate campaign case")
        seen.add(key)
        cert=row["certificate"]
        if row["variant"]=="large":
            clauses,n,sat=row["clauses"],cert["n"],False
        else:
            clauses,n,sat=mapping[key]
        expected="SAT" if sat else "UNSAT"
        require(cert["verdict"]==expected and cert["cnf_sha256"]==c.digest(clauses),
                "campaign formula mismatch")
        yield ("/".join(key),"retained-coverage",n,clauses,expected,{})
    for row in results["refutation"]["stress_cases"]:
        expected="SAT" if row["expected_model_count"] else "UNSAT"
        require(row["certificate"]["verdict"]==expected and
                row["certificate"]["cnf_sha256"]==c.digest(row["clauses"]),
                "stress formula mismatch")
        yield (row["case"],"retained-stress",row["n"],row["clauses"],expected,
               {"expected_model_count":row["expected_model_count"],"stress_scope":row["scope"]})
    m=external.manifest()
    require(m["revision"]=="fc0e735aff48989326f256121b5ed6fc585858c3","external revision changed")
    for row in m["cases"]:
        raw=external.read_case(corpus,row)
        n,clauses=external.parse_dimacs(raw)
        # Both solvers receive identical clause order; remove only repeated
        # literals within a clause (keeping first occurrence).
        normalized=[list(dict.fromkeys(clause)) for clause in clauses]
        yield (row["path"],"external-"+row["group"],n,normalized,row["expected"].upper(),
               {"original_sha256":hashlib.sha256(raw).hexdigest(),"source_blob":row["blob"],
                "source_revision":m["revision"],"normalization":"remove repeated literals only"})


def summarize(rows):
    out={}
    for group in sorted({r["group"] for r in rows}):
        chosen=[r for r in rows if r["group"]==group]
        out[group]={"cases":len(chosen),"expected_sat":sum(r["expected"]=="SAT" for r in chosen)}
        for name in ("candidate","glucose4"):
            entries=[r[name] for r in chosen]
            out[group][name]={"verified_sat":sum(r["verified"] and r["decision"]=="SAT" for r in entries),
                "verified_unsat":sum(r["verified"] and r["decision"]=="UNSAT" for r in entries),
                "uncredited":sum(not r["verified"] for r in entries),
                "reported_unknown":sum(r["decision"]=="UNKNOWN" for r in entries),
                "search_ns":sum(r["search_ns"] for r in entries),
                "verification_ns":sum(r.get("verification_ns",0) for r in entries)}
    return out


def run(corpus,output):
    current=agent.subject()
    output=output.resolve()
    require(output.is_relative_to(ROOT/"artifacts"),"output path")
    output.mkdir(parents=True,exist_ok=False)
    rows=[]
    try:
        require(importlib.metadata.version("python-sat")=="1.8.dev24","comparator version")
        campaign=agent.campaign(current)
        require(campaign["body"]["status"]=="AUTOMATED_PROFILE_COMPLETE"
                and campaign["sha256"]==c.digest(campaign["body"]),"campaign incomplete")
        selected=list(inputs(campaign["body"]["results"],corpus))
        require(len(selected)==1040 and len({(x[0],x[1]) for x in selected})==1040,
                "case inventory changed")
        require(sum(x[1]=="retained-coverage" for x in selected)==975
                and sum(x[1]=="retained-stress" for x in selected)==33,"retained inventory")
        # Two compulsory small SAT/UNSAT checks exercise both certificate paths.
        for name,cnf,expected in (("sat",[[1]],"SAT"),("unsat",[[1],[-1]],"UNSAT")):
            r=evaluate(name,"preflight",1,cnf,expected)
            require(r["candidate"]["verified"] and r["glucose4"]["verified"],"preflight")
        with (output/"cases.jsonl").open("w",encoding="utf-8") as stream:
            for name,group,n,cnf,expected,meta in selected:
                row=evaluate(name,group,n,cnf,expected,**meta)
                rows.append(row)
                stream.write(json.dumps(row,sort_keys=True,allow_nan=False)+"\n")
                stream.flush()
        require(agent.subject()==current,"source changed")
        summary={"schema":"remetheon.tga.coverage-comparison/1","subject":current,
            "campaign_sha256":campaign["sha256"],"case_count":len(rows),"groups":summarize(rows),
            "candidate_limits":vars(CANDIDATE_LIMITS),"checker_work_limit":search.MAX_WORK,
            "comparator":{"version":"python-sat 1.8.dev24 / Glucose4",
                          "conflict_limit":GLUCOSE_CONFLICT_LIMIT,"proof_limits":PROOF_LIMITS},
            "environment":{"python":platform.python_version(),"platform":platform.platform()},
            "scope":"coverage-search comparison, retained controls and reused frozen external general CNF",
            "equal_budget":False,"held_out_tga_graphs":False,"independent_scientific_acceptance":False,
            "perfect_rating_earned":False,"release_disposition":"HOLD"}
        (output/"summary.json").write_text(json.dumps(summary,indent=2,sort_keys=True)+"\n")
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
    p.add_argument("--output",type=Path,required=True)
    args=p.parse_args()
    run(args.corpus,args.output)
