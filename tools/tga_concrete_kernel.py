"""Translate bounded actual TGA refutations to concrete Lean proof terms.

The generated proof supplies no assumptions about UNSAT. Clause membership
and each local inference premise are discharged by kernel-reduced decide.
The translator is not itself formally verified. No native_decide or model calls.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile

from tools import tga_dual_certificate as c
from tools import tga_dual_formal_audit as audit
from tools import tga_improvement_agent as agent
from tools import tga_search_certificate as search

ROOT = agent.ROOT
MAX_STEPS = 128
MAX_CLAUSES = 128
MAX_VARIABLES = 32
BATCHES = ("smoke",) + tuple(f"batch-{i:02d}" for i in range(1,9))
# Exact reviewed dimensions, not caller-supplied arbitrary budget increases.
DEFERRED = {
    "and-128": (128,129,129), "and-256": (256,257,257),
    "and-512": (512,513,513), "or-128": (128,129,129),
    "or-256": (256,257,257), "or-512": (512,513,513),
    "full-7": (7,128,191), "pairs-6": (12,70,158),
    "pairs-7": (14,135,318), "pairs-8": (16,264,638),
}
DEFERRED_BATCHES = tuple("deferred-"+name for name in DEFERRED)
MAX_EXTENDED_SOURCE = 1024*1024
HELPERS = ("all_at", "checked_conflict", "checked_unit")
EXPECTED_CASES = ("dag-006", "dag-087", "dag-111", "dag-112",
                  "grounded-cycle", "ungrounded-cycle",
                  "modeled-Birch-Swinnerton-Dyer", "modeled-Hodge",
                  "modeled-Navier-Stokes", "modeled-P-versus-NP",
                  "modeled-Poincare", "modeled-Riemann", "modeled-Yang-Mills",
                  "full-5", "pairs-5")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def write(path, data):
    path.write_text(json.dumps(data, indent=2, sort_keys=True, allow_nan=False) + "\n",
                    encoding="utf-8")


def literal(lit, n):
    require(type(lit) is int and 1 <= abs(lit) <= n, "literal range")
    return f"(({abs(lit)-1} : Fin {n}), {'true' if lit>0 else 'false'})"


def clause(row,n):
    return "[" + ", ".join(literal(x,n) for x in row) + "]"


def translate(clauses,n,packet,*,deferred_case=None):
    """Check syntax and tree shape only. Lean must check local rule premises."""
    search.validate(clauses,n)
    if deferred_case is None:
        require(n<=MAX_VARIABLES and len(clauses)<=MAX_CLAUSES,"kernel formula budget")
    else:
        require(deferred_case in DEFERRED,"unknown deferred profile")
    require(type(packet) is dict and set(packet)=={"schema","cnf_sha256","n","steps"}
            and packet["schema"]=="remetheon.tga.explicit-refutation/1"
            and type(packet["n"]) is int and packet["n"]==n
            and packet["cnf_sha256"]==c.digest(clauses),"refutation binding")
    steps=packet["steps"]
    require(type(steps) is list and bool(steps),"kernel step shape")
    if deferred_case is None:
        require(len(steps)<=MAX_STEPS,"kernel step budget")
    else:
        require((n,len(clauses),len(steps))==DEFERRED[deferred_case],
                "deferred profile dimensions changed")
    nodes=[]
    pending=[([],None,0)]
    for step in steps:
        require(bool(pending),"extra tree step")
        p,parent,slot=pending.pop()
        require(type(step) is list and len(step)>=2 and type(step[0]) is str
                and type(step[1]) is int,"step shape")
        op,idx=step[:2]
        node={"p":p,"step":step,"children":[],"parent":parent}
        k=len(nodes)
        nodes.append(node)
        if parent is not None:
            nodes[parent]["children"][slot]=k
        if op=="split":
            require(len(step)==2 and 1<=idx<=n,"split range")
            node["children"]=[None,None]  # true, false in transcript order
            pending.extend([([-idx]+p,k,1),([idx]+p,k,0)])
        elif op=="unit":
            require(len(step)==3 and 0<=idx<len(clauses),"unit shape")
            lit=step[2]
            literal(lit,n)
            node["children"]=[None]
            pending.append(([lit]+p,k,0))
        elif op=="conflict":
            require(len(step)==2 and 0<=idx<len(clauses),"conflict shape")
        else:
            raise ValueError("unknown proof step")
    require(not pending,"incomplete proof tree")
    # Only validated integers and fixed source syntax enter generated Lean.
    # Explicit clause values avoid partial indexing or hidden default clauses.
    lines=["import TGAConcreteRefutation","open TGACoverage TGAKernel",
           "namespace ConcreteTGA", "set_option maxHeartbeats 4000000",
           "set_option maxRecDepth 4096",
           f"def cnf : List (Clause {n}) := ["+",\n  ".join(clause(row,n) for row in clauses)+"]"]
    if deferred_case is not None:
        # Preserve exact clause order and signed values. Reuse definitions rather
        # than emit a full literal list at every node of a long unit chain.
        lines=lines[:3]+["set_option maxHeartbeats 12000000",
                         "set_option maxRecDepth 16384"]
        lines.extend(f"private def row{i} : Clause {n} := {clause(row,n)}"
                     for i,row in enumerate(clauses))
        lines.append(f"def cnf : List (Clause {n}) := ["+
                     ", ".join(f"row{i}" for i in range(len(clauses)))+"]")
        for k,node in enumerate(nodes):
            parent=node["parent"]
            rhs="[]" if parent is None else f"{literal(node['p'][0],n)} :: state{parent}"
            lines.append(f"private def state{k} : Clause {n} := {rhs}")
    for k in reversed(range(len(nodes))):
        node=nodes[k]
        op,idx,*rest=node["step"]
        p=clause(node["p"],n) if deferred_case is None else f"state{k}"
        children=node["children"]
        if op in ("conflict","unit"):
            row=clause(clauses[idx],n) if deferred_case is None else f"row{idx}"
        if op=="conflict":
            rhs=f"checked_conflict cnf {p} {row} (by decide) (by decide)"
        elif op=="unit":
            rhs=(f"checked_unit cnf {p} {row} {literal(rest[0],n)} "
                 f"(by decide) (by decide) node{children[0]}")
        else:
            rhs=f"Refutation.split (x := ({idx-1} : Fin {n})) node{children[1]} node{children[0]}"
        lines.append(f"private theorem node{k} : Refutation cnf {p} :=\n  {rhs}")
    lines.extend([f"theorem certificate_unsat : ¬ ∃ s : Fin {n} → Bool, SatCNF s cnf :=",
                  "  root_refutation_unsat cnf node0","end ConcreteTGA",
                  "#print axioms ConcreteTGA.certificate_unsat",""])
    source="\n".join(lines)
    if deferred_case is not None:
        require(len(source.encode("utf-8"))<=MAX_EXTENDED_SOURCE,"extended source byte limit")
    return source


def catalog(results):
    """Bind every explicit UNSAT packet to its exact campaign formula."""
    formulas={}
    for r in results["encoding"]["cases"]:
        key=(r["case"],r["variant"])
        require(key not in formulas,"duplicate encoding key")
        formulas[key]=(r["clauses"],len(r["leaves"]))
    for r in results["search"]["cases"]:
        if r["variant"]=="large":
            key=(r["case"],r["variant"])
            require(key not in formulas,"duplicate large formula")
            formulas[key]=(r["clauses"],r["certificate"]["n"])
    rows={}
    def add(key,cnf,n,packet):
        require(key not in rows,"duplicate concrete key")
        search.validate(cnf,n)
        require(packet["schema"]=="remetheon.tga.explicit-refutation/1"
                and type(packet["n"]) is int and packet["n"]==n
                and packet["cnf_sha256"]==c.digest(cnf),"catalog formula binding")
        require(type(packet["steps"]) is list and 1<=len(packet["steps"])<=search.MAX_EVENTS,
                "catalog step count")
        rows[key]=(cnf,n,packet)
    for r in results["refutation"]["prior_refutations"]:
        key=(r["case"],r["variant"])
        cnf,n=formulas[key]
        add(key,cnf,n,r["refutation"])
    for r in results["refutation"]["stress_cases"]:
        if "refutation" in r:
            add((r["case"],"stress"),r["clauses"],r["n"],r["refutation"])
    require(len(rows)==results["refutation"]["refutation_count"]==417,"catalog coverage")
    return rows


def partition(rows):
    """Deterministic nonoverlapping smoke/batch/deferred partition."""
    smoke=[(name,"stress" if name in ("full-5","pairs-5") else "original")
           for name in EXPECTED_CASES]
    eligible=[]
    deferred=[]
    records=[]
    for key,(cnf,n,packet) in sorted(rows.items()):
        limits=[]
        if n>MAX_VARIABLES:
            limits.append("variables")
        if len(cnf)>MAX_CLAUSES:
            limits.append("clauses")
        if len(packet["steps"])>MAX_STEPS:
            limits.append("steps")
        (deferred if limits else eligible).append(key)
        records.append({"case":key[0],"variant":key[1],"n":n,"clauses":len(cnf),
                        "steps":len(packet["steps"]),"cnf_sha256":c.digest(cnf),
                        "refutation_sha256":c.digest(packet),"exceeds":limits})
    require(len(rows)==417 and len(eligible)==407 and len(deferred)==10,
            "catalog limit partition changed")
    require(len(smoke)==len(set(smoke))==15 and set(smoke)<=set(eligible),"smoke coverage")
    remaining=sorted(set(eligible)-set(smoke))
    require(len(remaining)==392,"batch coverage")
    batches={"smoke":smoke}
    batches.update({name:remaining[i*49:(i+1)*49] for i,name in enumerate(BATCHES[1:])})
    flat=[key for group in batches.values() for key in group]
    require(len(flat)==len(set(flat))==407 and set(flat)==set(eligible)
            and set(flat).isdisjoint(deferred),"batch partition overlap")
    membership={key:name for name,group in batches.items() for key in group}
    for row in records:
        row["batch"]=membership.get((row["case"],row["variant"]),"deferred")
    return batches,{"schema":"remetheon.tga.kernel-batch-plan/1","total":417,
                    "eligible":407,"deferred":10,"batches":{k:len(v) for k,v in batches.items()},
                    "limits":{"variables":MAX_VARIABLES,"clauses":MAX_CLAUSES,"steps":MAX_STEPS},
                    "cases":records}


def deferred_batches(rows,plan):
    expected={(r["case"],r["variant"]) for r in plan["cases"] if r["batch"]=="deferred"}
    batches={}
    for name,dimensions in DEFERRED.items():
        key=(name,"large" if name.startswith(("and-","or-")) else "stress")
        require(key in rows,"missing deferred case")
        cnf,n,packet=rows[key]
        require((n,len(cnf),len(packet["steps"]))==dimensions,
                "deferred inventory changed")
        batches["deferred-"+name]=[key]
    require({key for group in batches.values() for key in group}==expected,
            "deferred partition mismatch")
    return batches


def compile_lean(args,env,timeout=120):
    return subprocess.run(["lean","-DwarningAsError=true",*map(str,args)],
                          env=env,capture_output=True,text=True,timeout=timeout)


def run_batch(output,current,batch):
    ver=subprocess.run(["lean","--version"],capture_output=True,text=True,timeout=15)
    require(ver.returncode==0 and ver.stdout.startswith("Lean (version 4.14.0"),"Lean version")
    campaign=agent.campaign(current)
    body=campaign["body"]
    require(body["status"]=="AUTOMATED_PROFILE_COMPLETE" and
            campaign["sha256"]==c.digest(body),"source campaign incomplete")
    rows=catalog(body["results"])
    batches,plan=partition(rows)
    write(output/"batch-plan.json",plan)
    extended=batch in DEFERRED_BATCHES
    if extended:
        batches.update(deferred_batches(rows,plan))
    selected=batches[batch]
    write(output/"campaign-binding.json",{"subject":current,"campaign_sha256":campaign["sha256"],
          "refutation_task_sha256":c.digest(body["results"]["refutation"]),
          "encoding_task_sha256":c.digest(body["results"]["encoding"])})
    source_paths=[ROOT/"formal/TGACoverageEncoding.lean",ROOT/"formal/TGAConcreteRefutation.lean"]
    sources={p.name:p.read_bytes() for p in source_paths}
    records=[]
    write(output/"case-progress.json",{"batch":batch,"expected":len(selected),"completed":records})
    with tempfile.TemporaryDirectory(prefix="tga-kernel-") as tmp:
        root=Path(tmp)
        env={**os.environ,"LEAN_PATH":str(root)}
        for path in source_paths:
            # Stage exact source beside the corresponding .olean.
            (root/path.name).write_bytes(sources[path.name])
        for path in source_paths:
            proc=compile_lean(["--root="+str(root),"-o",root/(path.stem+".olean"),root/path.name],env)
            (output/(path.stem+"-stdout.txt")).write_text(proc.stdout,encoding="utf-8")
            (output/(path.stem+"-stderr.txt")).write_text(proc.stderr,encoding="utf-8")
            require(proc.returncode==0,"Lean helper compilation failed: "+path.name)
        helper_axioms=audit.parse((output/"TGAConcreteRefutation-stdout.txt").read_text(),
                                  "TGAKernel",HELPERS)
        for idx,key in enumerate(selected):
            name,variant=key
            cnf,n,packet=rows[key]
            stem=f"case-{idx:02d}"
            source=translate(cnf,n,packet,deferred_case=name if extended else None)
            (output/(stem+".lean")).write_text(source,encoding="utf-8")
            write(output/(stem+".json"),{"case":name,"variant":variant,"clauses":cnf,"n":n,"refutation":packet})
            proc=compile_lean([output/(stem+".lean")],env,timeout=240 if extended else 120)
            (output/(stem+"-stdout.txt")).write_text(proc.stdout,encoding="utf-8")
            (output/(stem+"-stderr.txt")).write_text(proc.stderr,encoding="utf-8")
            require(proc.returncode==0,"concrete kernel rejection: "+name)
            axioms=audit.parse(proc.stdout,"ConcreteTGA",("certificate_unsat",))
            records.append({"case":name,"variant":variant,"stem":stem,"n":n,"clauses":len(cnf),
                            "steps":len(packet["steps"]),"cnf_sha256":c.digest(cnf),
                            "refutation_sha256":c.digest(packet),
                            "source_sha256":hashlib.sha256(source.encode("utf-8")).hexdigest(),"axioms":axioms})
            write(output/"case-progress.json",{"batch":batch,"expected":len(selected),"completed":records})
        # Well-formed but false local conflict premise, in a satisfiable formula.
        # The translator deliberately permits it; Lean must reject the proof.
        cnf=[[1]]
        invalid={"schema":"remetheon.tga.explicit-refutation/1","cnf_sha256":c.digest(cnf),
                 "n":1,"steps":[["conflict",0]]}
        negative=output/"negative.lean"
        negative.write_text(translate(cnf,1,invalid),encoding="utf-8")
        write(output/"negative.json",{"clauses":cnf,"n":1,"refutation":invalid})
        proc=compile_lean([negative],env)
        (output/"negative-stdout.txt").write_text(proc.stdout,encoding="utf-8")
        (output/"negative-stderr.txt").write_text(proc.stderr,encoding="utf-8")
        require(proc.returncode!=0 and "decide" in (proc.stdout+proc.stderr),
                "invalid concrete proof was not rejected at decidable premise")
    require(agent.subject()==current and all(p.read_bytes()==sources[p.name] for p in source_paths),
            "source changed during kernel campaign")
    summary={"schema":"remetheon.tga.concrete-kernel/1","subject":current,
             "lean_version":ver.stdout.strip(),"campaign_sha256":campaign["sha256"],
             "source_sha256":{k:hashlib.sha256(v).hexdigest() for k,v in sources.items()},
             "helper_axioms":helper_axioms,"batch":batch,"batch_plan_sha256":c.digest(plan),
             "cases":records,"case_count":len(records),
             "steps_checked":sum(r["steps"] for r in records),"false_premise_rejected":True,
             "scope":"concrete encoded CNF unsatisfiability; not full Python refinement or mathematical theorem proof",
             "python_refinement_verified":False,"perfect_rating_earned":False,"release_disposition":"HOLD"}
    write(output/"summary.json",summary)
    print(json.dumps({k:v for k,v in summary.items() if k!="cases"},sort_keys=True))


def run(output,batch="smoke"):
    require(batch in BATCHES+DEFERRED_BATCHES,"unknown kernel batch")
    current=agent.subject()
    output=output.resolve()
    require(output.is_relative_to(ROOT/"artifacts"),"output path")
    output.mkdir(parents=True,exist_ok=False)
    try:
        run_batch(output,current,batch)
    except Exception as exc:
        write(output/"incomplete.json",{"subject":current,"batch":batch,
              "status":"INCOMPLETE","error_type":type(exc).__name__,
              "diagnostic":str(exc)[:1000],"perfect_rating_earned":False,
              "release_disposition":"HOLD"})
        raise
    finally:
        (output/"SHA256SUMS").write_text("".join(
            hashlib.sha256(p.read_bytes()).hexdigest()+"  "+p.name+"\n"
            for p in sorted(output.iterdir()) if p.name!="SHA256SUMS"),encoding="ascii")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output",type=Path,required=True)
    p.add_argument("--batch",choices=BATCHES+DEFERRED_BATCHES,default="smoke")
    args=p.parse_args()
    run(args.output,args.batch)
