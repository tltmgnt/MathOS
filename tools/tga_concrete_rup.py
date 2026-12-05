"""Concrete fallback proof bridge: explicit witnesses, not trusted verdicts."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile

from tools import tga_dual_certificate as c
from tools import tga_improvement_agent as agent
from tools import tga_rup_formal_audit as formal
from tools import tga_dual_formal_audit as audit

ROOT=agent.ROOT
MAX_WORK=100_000_000
MAX_SOURCE=4*1024*1024
MAX_ADDITIONS=512
MAX_INPUT=32*1024*1024
SMOKE=("aim-50-1_6-no-1.cnf","aim-50-2_0-no-4.cnf")


def require(ok,message):
    if not ok:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def literal(x,n):
    require(type(x) is int and 1<=abs(x)<=n,"literal range")
    return f"({abs(x)-1}, {'true' if x>0 else 'false'})"


def clause(row,n):
    return "["+", ".join(literal(x,n) for x in row)+"]"


def witnesses(n,cnf,lines):
    require(type(n) is int and 0<=n<=512,"variable cap")
    require(type(cnf) is list and len(cnf)<=20_000 and
            all(type(row) is list for row in cnf),"formula shape")
    require(sum(map(len,cnf))<=200_000,"literal cap")
    require(type(lines) is list and len(lines)<=40_000 and
            all(type(line) is str for line in lines),"proof shape")
    require(sum(len(line.encode())+1 for line in lines)<=4_000_000,"proof bytes")
    rows=[list(row) for row in cnf]
    for row in rows:
        clause(row,n)
    # Indices refer to exact, unnormalized clauses. Duplicate literals
    # are considered only once when deciding the residual unit.
    work=0
    def tick(amount):
        nonlocal work
        work+=amount
        require(work<=MAX_WORK,"witness discovery work cap")

    def propagate(assumptions):
        assigned=set()
        trace=[]
        for x in assumptions:
            tick(1)
            if -x in assigned:
                return [["clash",x]]
            assigned.add(x)
        while True:
            changed=False
            for i,row in enumerate(rows):
                tick(1+len(row))
                if any(x in assigned for x in row):
                    continue
                free=set(x for x in row if -x not in assigned)
                if not free:
                    return trace+[["conflict",i]]
                if len(free)==1:
                    x=next(iter(free))
                    trace.append(["unit",i,x])
                    assigned.add(x)
                    changed=True
            require(changed,"no explicit unit conflict")
    additions=[]
    deletions=0
    for line in lines:
        fields=line.split()
        require(bool(fields),"empty proof line")
        deletion=fields[0]=="d"
        if deletion:
            fields=fields[1:]
        require(bool(fields) and fields[-1]=="0","missing proof terminator")
        row=[int(x) for x in fields[:-1]]
        clause(row,n)
        if deletion:
            deletions+=1
            continue
        require(len(additions)<MAX_ADDITIONS,"addition cap")
        trace=propagate([-x for x in row])
        additions.append({"row":row,"trace":trace})
        rows.append(row)
    finish=propagate([])
    return {"additions":additions,"finish":finish,"deletions_ignored":deletions,
            "work_units":work,"unit_steps":sum(s[0]=="unit" for a in additions for s in a["trace"])
                         +sum(s[0]=="unit" for s in finish)}


def translate(n,cnf,packet):
    def step(s,available):
        if s[0]=="clash":
            return ".clash "+literal(s[1],n)
        require(0<=s[1]<available,"future or missing clause")
        if s[0]=="conflict":
            return f".conflict row{s[1]}"
        require(s[0]=="unit","step shape")
        return f".unit row{s[1]} "+literal(s[2],n)
    def trace(steps,available):
        return "["+",\n  ".join(step(s,available) for s in steps)+"]"
    lines=["import TGARupChecker","open TGACoverage TGARup","namespace ConcreteRup",
           "set_option maxHeartbeats 12000000","set_option maxRecDepth 16384"]
    for i,row in enumerate(cnf):
        lines.append(f"private def row{i} : Clause {n} := "+clause(row,n))
    lines.append(f"def db0 : List (Clause {n}) := ["+
                 ", ".join(f"row{i}" for i in range(len(cnf)))+"]")
    lines.extend([
        "private theorem extendSat {n : Nat} (s : Fin n → Bool) (db : List (Clause n))",
        "    (row : Clause n) (tr : List (UPStep n))",
        "    (hc : checkRUP db row tr = true) (hs : SatCNF s db) :",
        "    SatCNF s (row :: db) := by",
        "  intro r hm",
        "  cases List.mem_cons.mp hm with",
        "  | inl he =>",
        "    subst r",
        "    exact checkRUP_sound db row tr hc s hs",
        "  | inr hm => exact hs r hm"])
    for i,a in enumerate(packet["additions"]):
        index=len(cnf)+i
        lines.append(f"private def row{index} : Clause {n} := "+clause(a["row"],n))
        lines.append(f"private def trace{i} : List (UPStep {n}) := "+trace(a["trace"],index))
        lines.append(f"private def db{i+1} : List (Clause {n}) := row{index} :: db{i}")
        lines.append(f"private theorem checked{i} : checkRUP db{i} row{index} trace{i} = true := by decide")
        prior="hs" if i==0 else f"(chain{i-1} s hs)"
        lines.extend([f"private theorem chain{i} (s : Fin {n} → Bool) (hs : SatCNF s db0) :",
                      f"    SatCNF s db{i+1} :=",
                      f"  extendSat s db{i} row{index} trace{i} checked{i} {prior}"])
    count=len(packet["additions"])
    lines.append(f"private def finish : List (UPStep {n}) := "+
                 trace(packet["finish"],len(cnf)+count))
    lines.extend([f"private theorem finalCheck : checkUP db{count} [] finish = true := by decide",
                  f"theorem certificate_unsat : ¬ ∃ s : Fin {n} → Bool, SatCNF s db0 := by",
                  "  intro ⟨s, hs⟩",
                  f"  have ha : Agrees s ([] : Clause {n}) := by",
                  "    intro lit hm","    simp at hm",
                  f"  exact checkUP_sound db{count} [] finish finalCheck s ha "+
                  ("hs" if count==0 else f"(chain{count-1} s hs)"),
                  "end ConcreteRup","#print axioms ConcreteRup.certificate_unsat",""])
    source="\n".join(lines)
    require(len(source.encode())<=MAX_SOURCE,"source byte cap")
    return source


def read_report(folder,current,schema):
    require(folder.is_dir() and not folder.is_symlink(),"report directory")
    paths=list(folder.iterdir())
    require({p.name for p in paths}=={"summary.json","cases.jsonl","SHA256SUMS"}
            and all(p.is_file() and not p.is_symlink() for p in paths),"report members")
    require(sum(p.stat().st_size for p in paths)<=MAX_INPUT,"report byte cap")
    files={p.name:p.read_bytes() for p in paths}
    manifest={}
    for line in files["SHA256SUMS"].decode("ascii").splitlines():
        digest,name=line.split("  ")
        require(name not in manifest and name in ("summary.json","cases.jsonl"),"manifest member")
        manifest[name]=digest
    require(set(manifest)=={"summary.json","cases.jsonl"} and
            all(sha(files[name])==digest for name,digest in manifest.items()),"manifest binding")
    summary=json.loads(files["summary.json"])
    require(summary["subject"]==current and summary["schema"]==schema,"report subject/schema")
    rows=[json.loads(line) for line in files["cases.jsonl"].splitlines()]
    require(len(rows)==summary["case_count"] and
            len({(r["case"],r["group"]) for r in rows})==len(rows),"report count")
    return rows,sha(files["SHA256SUMS"])


def run(portfolio,external,output):
    current=agent.subject()
    output=output.resolve()
    require(output.is_relative_to(ROOT/"artifacts"),"output path")
    output.mkdir(parents=True,exist_ok=False)
    records=[]
    try:
        # Recompile the already accepted abstract checker on this exact head.
        formal.run(output.parent/"tga-rup-formal-bridge")
        a,ah=read_report(portfolio,current,"remetheon.tga.search-portfolio/1")
        b,bh=read_report(external,current,"remetheon.tga.external-validation-results/1")
        require(len(a)==1040 and len(b)==32,"inventory")
        require(sum(r.get("input_status")=="INPUT_REJECTED" for r in b)==1,"rejection inventory")
        selected=[]
        for origin,rows in (("portfolio",a),("external",b)):
            for r in rows:
                if r.get("input_status")=="INPUT_REJECTED":
                    require(r["solver_executed"] is False,"rejected source executed")
                    continue
                p=r["portfolio"]
                f=p["final"]
                require(c.digest(r["clauses"])==r["cnf_sha256"] and f["verified"] is True
                        and f["decision"]==r["expected"],"formula or result binding")
                if p["stage"]=="GLUCOSE4" and f["decision"]=="UNSAT":
                    require(p["independent_rup_replay"]["verified"] is True,"missing second replay")
                    lines=f["certificate"]["certificate"]
                    packet=witnesses(r["n"],r["clauses"],lines)
                    require(len(packet["additions"])==p["independent_rup_replay"]["additions"]
                            and packet["deletions_ignored"]==p["independent_rup_replay"]["deletions_ignored"],
                            "proof inventory mismatch")
                    selected.append((origin,r,lines,packet))
        require(len(selected)==26 and sum(len(x[3]["additions"]) for x in selected)==2652,
                "fallback inventory changed")
        catalog=[{"origin":origin,"case":r["case"],"group":r["group"],"n":r["n"],
                  "cnf_sha256":r["cnf_sha256"],"proof_sha256":c.digest(lines),
                  "witness_sha256":c.digest(packet),"additions":len(packet["additions"]),
                  "unit_steps":packet["unit_steps"]} for origin,r,lines,packet in selected]
        formal.write(output/"catalog.json",catalog)
        smoke=[x for x in selected if Path(x[1]["case"]).name in SMOKE]
        require(len(smoke)==2 and {Path(x[1]["case"]).name for x in smoke}==set(SMOKE),
                "smoke selection mismatch")
        with tempfile.TemporaryDirectory(prefix="tga-rup-concrete-") as tmp:
            root=Path(tmp)
            env={**os.environ,"LEAN_PATH":tmp}
            for name in formal.SOURCES:
                source=ROOT/"formal"/name
                (root/name).write_bytes(source.read_bytes())
                result=subprocess.run(["lean","-DwarningAsError=true","--root="+tmp,
                    "-o",str(root/(Path(name).stem+".olean")),str(root/name)],
                    env=env,capture_output=True,text=True,timeout=120)
                (output/(Path(name).stem+"-stdout.txt")).write_text(result.stdout)
                (output/(Path(name).stem+"-stderr.txt")).write_text(result.stderr)
                require(result.returncode==0,"helper compile: "+name)
            audit.parse((output/"TGARupChecker-stdout.txt").read_text(),"TGARup",formal.NAMES)
            for i,(origin,r,lines,packet) in enumerate(smoke):
                stem=f"case-{i:02d}"
                source=translate(r["n"],r["clauses"],packet)
                formal.write(output/(stem+".json"),{"origin":origin,"case":r["case"],"n":r["n"],
                             "clauses":r["clauses"],"proof":lines,"witness":packet})
                path=output/(stem+".lean")
                path.write_text(source)
                result=subprocess.run(["lean","-DwarningAsError=true",str(path)],env=env,
                                      capture_output=True,text=True,timeout=240)
                (output/(stem+"-stdout.txt")).write_text(result.stdout)
                (output/(stem+"-stderr.txt")).write_text(result.stderr)
                require(result.returncode==0,"concrete proof rejected: "+r["case"])
                axioms=audit.parse(result.stdout,"ConcreteRup",("certificate_unsat",))
                records.append({"case":r["case"],"origin":origin,"cnf_sha256":r["cnf_sha256"],
                    "proof_sha256":c.digest(lines),"witness_sha256":c.digest(packet),
                    "source_sha256":sha(source.encode()),"axioms":axioms,
                    "additions":len(packet["additions"]),"unit_steps":packet["unit_steps"]})
                formal.write(output/"progress.json",records)
        require(agent.subject()==current,"source changed")
        formal.write(output/"summary.json",{"schema":"remetheon.tga.concrete-rup/1",
            "subject":current,"portfolio_manifest_sha256":ah,"external_manifest_sha256":bh,
            "source_sha256":{name:sha((ROOT/"formal"/name).read_bytes()) for name in formal.SOURCES},
            "catalog_count":len(catalog),"kernel_accepted_cases":len(records),"cases":records,
            "deferred":24,"python_refinement_verified":False,"release_disposition":"HOLD"})
    except Exception as exc:
        formal.write(output/"incomplete.json",{"subject":current,"completed":len(records),
            "error_type":type(exc).__name__,"diagnostic":str(exc)[:1000],"release_disposition":"HOLD"})
        raise
    finally:
        (output/"SHA256SUMS").write_text("".join(sha(p.read_bytes())+"  "+p.name+"\n"
            for p in sorted(output.iterdir()) if p.name!="SHA256SUMS"))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--portfolio",type=Path,required=True)
    parser.add_argument("--external",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    run(args.portfolio,args.external,args.output)
