"""Disjoint external CNF validation of the frozen research search portfolio."""
import argparse
import hashlib
import importlib.metadata
import json
from pathlib import Path
import time

from tools import tga_search_portfolio as p
from tools import tga_comparative_benchmark as b
from tools import tga_dual_certificate as c
from tools import tga_improvement_agent as agent
from remetheon.research import pnp_external_satlib as external

ROOT=agent.ROOT
MANIFEST=ROOT/"evidence/research/tga-external-validation.json"
REVISION="fc0e735aff48989326f256121b5ed6fc585858c3"
GROUPS=("aim_sat","aim_unsat","flat","dubois")
# Pinned malformed source discovered in the first validation run. Do not
# repair it, replace it, silently normalize missing terminators, or credit it.
KNOWN_REJECTED={
    "testdata/satlib/unsat-dimacs-dubois/dubois100.cnf":
        ("8daf3b32dcb4ab1655723080b59c7d438cffa813",
         "missing header, clause terminator or clause count mismatch")
}
DIRS={"aim_sat":"file-dimacs-aim","aim_unsat":"file-dimacs-aim",
      "flat":"sat-flat125-301","dubois":"unsat-dimacs-dubois"}


def require(ok,message):
    if not ok:
        raise ValueError(message)


def expected(group):
    return "sat" if group in ("aim_sat","flat") else "unsat"


def select(candidates,prior):
    """Deterministic disjoint file selection, not semantic deduplication."""
    old_blobs={r["blob"] for r in prior}
    old_paths={r["path"] for r in prior}
    selected=[]
    population={}
    for group in GROUPS:
        eligible=sorted((r for r in candidates if r["group"]==group
                         and r["blob"] not in old_blobs and r["path"] not in old_paths),
                        key=lambda r:(r["blob"],r["path"]))
        population[group]=len(eligible)
        require(len(eligible)>=8,"insufficient unused files")
        selected.extend({**r,"expected":expected(group)} for r in eligible[:8])
    require(len({r["blob"] for r in selected})==len({r["path"] for r in selected})==32,
            "duplicate validation files")
    return selected,population


def inventory(corpus):
    """Recompute the frozen selection from the pinned checkout bytes."""
    rows=[]
    for group in GROUPS:
        folder=corpus/"testdata"/"satlib"/DIRS[group]
        require(folder.is_dir(),"missing corpus stratum")
        for path in sorted(folder.glob("*.cnf")):
            require(path.is_file() and not path.is_symlink(),"invalid source file")
            if group.startswith("aim") and (("-no-" in path.name)!=(group=="aim_unsat")):
                continue
            require(path.stat().st_size<=external.MAX_BYTES,"corpus file cap")
            raw=path.read_bytes()
            rows.append({"group":group,"path":path.relative_to(corpus).as_posix(),
                         "blob":external.blob_sha(raw),"size":len(raw)})
    return rows


def load_cases(corpus):
    m=json.loads(MANIFEST.read_text())
    prior=external.manifest()
    require(m["schema"]=="remetheon.tga.external-validation/1"
            and m["repository"]==prior["repository"]=="mitchellh/go-sat"
            and m["revision"]==prior["revision"]==REVISION,"corpus revision")
    chosen,population=select(inventory(corpus),prior["cases"])
    require(chosen==m["cases"] and population==m["population"]
            and population=={"aim_sat":44,"aim_unsat":20,"flat":96,"dubois":9},
            "frozen selection mismatch")
    for row in chosen:
        raw=external.read_case(corpus,row)
        yield row,decode_case(row,raw)


def decode_case(row,raw):
    require(len(raw)==row["size"] and external.blob_sha(raw)==row["blob"],
            "pinned source byte mismatch")
    digest=hashlib.sha256(raw).hexdigest()
    try:
        n,cnf=external.parse_dimacs(raw)
    except ValueError as exc:
        # Only the reviewed exact byte identity and exact strict-parser
        # diagnostic may be retained as a known rejected input.
        require(KNOWN_REJECTED.get(row["path"])==(row["blob"],str(exc)),
                "unexpected strict DIMACS rejection: "+row["path"]+": "+str(exc))
        return {"status":"INPUT_REJECTED","reason":str(exc),"source_sha256":digest}
    require(row["path"] not in KNOWN_REJECTED,"known rejected input unexpectedly parsed")
    return {"status":"READY","n":n,
            "clauses":[list(dict.fromkeys(clause)) for clause in cnf],
            "source_sha256":digest}


def rejected_record(row,decoded):
    require(decoded["status"]=="INPUT_REJECTED" and
            KNOWN_REJECTED.get(row["path"])==(row["blob"],decoded["reason"]),
            "unexpected rejected input")
    return {"case":row["path"],"group":row["group"],"expected":row["expected"].upper(),
            "source_blob":row["blob"],"source_sha256":decoded["source_sha256"],
            "source_revision":REVISION,"input_status":"INPUT_REJECTED",
            "input_reason":decoded["reason"],"solver_executed":False}


def evaluate(row,n,cnf,raw_digest):
    reference=row["expected"].upper()
    original=b.candidate(n,cnf)
    glucose=b.comparator(n,cnf)
    start=time.perf_counter_ns()
    portfolio=p.portfolio(n,cnf)
    elapsed=time.perf_counter_ns()-start
    for result in (original,glucose,portfolio["final"]):
        require(not result["verified"] or result["decision"]==reference,
                "verified result disagrees with label: "+row["path"])
    return {"case":row["path"],"group":row["group"],"expected":reference,
            "source_blob":row["blob"],"source_sha256":raw_digest,"source_revision":REVISION,
            "input_status":"READY","solver_executed":True,
            "n":n,"clauses":cnf,"cnf_sha256":c.digest(cnf),
            "candidate":original,"glucose4":glucose,"portfolio":portfolio,
            "portfolio_elapsed_ns":elapsed}


def summarize(rows):
    out={}
    for group in GROUPS:
        all_rows=[r for r in rows if r["group"]==group]
        selected=[r for r in all_rows if r["input_status"]=="READY"]
        require(all(r["input_status"]=="INPUT_REJECTED" for r in all_rows if r not in selected),
                "invalid input status")
        out[group]={"cases":len(all_rows),"evaluable":len(selected),
            "input_rejected":len(all_rows)-len(selected),
            "candidate_verified":sum(r["candidate"]["verified"] for r in selected),
            "glucose4_verified":sum(r["glucose4"]["verified"] for r in selected),
            "portfolio_verified":sum(r["portfolio"]["final"]["verified"] for r in selected),
            "portfolio_unknown":sum(r["portfolio"]["final"]["decision"]=="UNKNOWN" for r in selected),
            "fallback_attempts":sum(r["portfolio"]["stage"]=="GLUCOSE4" for r in selected),
            "recovered":sum(not r["candidate"]["verified"] and r["portfolio"]["final"]["verified"]
                            for r in selected),
            "regressions":sum(r["candidate"]["verified"] and not r["portfolio"]["final"]["verified"]
                              for r in selected)}
    return out


def run(corpus,output):
    current=agent.subject()
    require(importlib.metadata.version("python-sat")=="1.8.dev24","comparator version")
    require(p.FIRST_LIMITS==c.Limits(max_work=250_000),"frozen portfolio policy changed")
    output=output.resolve()
    require(output.is_relative_to(ROOT/"artifacts"),"output path")
    output.mkdir(parents=True,exist_ok=False)
    rows=[]
    try:
        fixtures=list(load_cases(corpus))
        require(len(fixtures)==32,"validation case count")
        with (output/"cases.jsonl").open("w",encoding="utf-8") as stream:
            for source,decoded in fixtures:
                if decoded["status"]=="INPUT_REJECTED":
                    row=rejected_record(source,decoded)
                else:
                    require(decoded["status"]=="READY","invalid decode status")
                    row=evaluate(source,decoded["n"],decoded["clauses"],decoded["source_sha256"])
                rows.append(row)
                stream.write(json.dumps(row,sort_keys=True,allow_nan=False)+"\n")
                stream.flush()
        rejected=[r for r in rows if r["input_status"]=="INPUT_REJECTED"]
        require(len(rows)==32 and len(rejected)==1 and
                {r["case"] for r in rejected}==set(KNOWN_REJECTED),
                "frozen rejection inventory changed")
        require(agent.subject()==current,"source changed")
        summary={"schema":"remetheon.tga.external-validation-results/1","subject":current,
            "manifest_sha256":hashlib.sha256(MANIFEST.read_bytes()).hexdigest(),
            "source_revision":REVISION,"case_count":len(rows),"evaluable_cases":len(rows)-len(rejected),
            "input_rejected":len(rejected),"rejected_inputs":rejected,"groups":summarize(rows),
            "candidate_limits":vars(b.CANDIDATE_LIMITS),"first_stage_limits":vars(p.FIRST_LIMITS),
            "fallback_conflict_limit":b.GLUCOSE_CONFLICT_LIMIT,"fallback_proof_limits":b.PROOF_LIMITS,
            "scope":"disjoint files in reused external CNF corpus, selected before execution",
            "equal_budget":False,"independently_curated_tga_graphs":False,
            "production_fallback_authorized":False,"perfect_rating_earned":False,
            "release_disposition":"HOLD"}
        (output/"summary.json").write_text(json.dumps(summary,sort_keys=True,indent=2)+"\n")
        print(json.dumps(summary,sort_keys=True))
    except Exception as exc:
        (output/"incomplete.json").write_text(json.dumps({"subject":current,"completed":len(rows),
            "error_type":type(exc).__name__,"diagnostic":str(exc)[:1000],"release_disposition":"HOLD"})+"\n")
        raise
    finally:
        (output/"SHA256SUMS").write_text("".join(hashlib.sha256(f.read_bytes()).hexdigest()+"  "+f.name+"\n"
            for f in sorted(output.iterdir()) if f.name!="SHA256SUMS"))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--corpus",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    run(args.corpus,args.output)
