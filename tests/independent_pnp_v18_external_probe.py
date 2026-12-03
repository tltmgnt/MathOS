"""Frozen external evaluation of v18; never tune any engine on these scores."""
import argparse,hashlib,json,os,resource,signal,statistics,subprocess,sys,time
from collections import Counter
from pathlib import Path
from mathos.research import pnp_external_satlib as corpus
from remetheon.research import pnp_v18_near_hall_portfolio as candidate
from remetheon.research import pnp_v18_general_fallback as previous
from remetheon.research import pnp_bucket_cdcl as bucket
from remetheon.research import pnp_bucket_cdcl_portfolio as main_portfolio
from mathos.research.pnp_evidence_scheduler import train
from mathos.research.pnp_failure_synthesis import audit as audit_v13
from mathos.research.pnp_structural_kernel import Budget,Exhausted
from independent_pnp_v18_library_probe import record
from independent_pnp_v18_near_hall_audit import candidate as audit_candidate
from independent_pnp_v18_general_fallback_audit import hybrid as audit_previous,bucket as audit_bucket
from independent_pnp_v18_multifamily_audit import model

BASE="837e2083970b9af0a873a399b9035aa474eda9fe"
MANIFEST=Path(__file__).resolve().parents[1]/"mathos/research/pnp_v18_frozen_external_manifest.json"
ARMS=("candidate","previous","bucket","main_portfolio","glucose4")
GROUPS=("uf20","uuf50","aim_sat","aim_unsat","flat","dubois")
STEPS,SECONDS,WALL,MEMORY,REPEATS=25000,1.25,3,512*1024*1024,3
LIBRARY_HASH="38183b12d698ccb6d4467b33a45dfc4620de6931d446b2ca69ace216848ffdf4"
MAX_REPORT=128_000_000


def digest(x):
    return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(",",":")).encode()).hexdigest()


def group(path):
    if not path.startswith("testdata/satlib/") or not path.endswith(".cnf"):return None
    if "/sat-uniform-20-91/" in path:return "uf20"
    if "/unsat-uniform-50-218/" in path:return "uuf50"
    if "/sat-flat125-301/" in path:return "flat"
    if "/unsat-dimacs-dubois/" in path:return "dubois"
    if "/file-dimacs-aim/" in path:
        if "-yes" in path:return "aim_sat"
        if "-no" in path:return "aim_unsat"
    return None


def selection(root):
    m=json.loads(MANIFEST.read_text())
    assert m["revision"]==subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()
    excluded={}
    def visit(x):
        if isinstance(x,list):
            for a in x:visit(a)
        elif isinstance(x,dict):
            if "blob" in x:
                assert x["blob"] not in excluded or x["path"]==excluded[x["blob"]]["path"]
                excluded[x["blob"]]=x
            for a in x.values():visit(a)
    for path in m["exclusions"]:visit(json.loads(MANIFEST.with_name(path).read_text()))
    assert len(excluded)==m["excluded_blobs"]==72
    tree=subprocess.check_output(["git","-C",str(root),"ls-tree","-r","-l","HEAD"],text=True)
    selected={g:[] for g in GROUPS}
    for line in tree.splitlines():
        info,path=line.split("\t",1);mode,kind,blob,size=info.split()
        g=group(path)
        if kind!="blob" or g is None or blob in excluded:continue
        selected[g].append(dict(group=g,expected="sat" if g in ("uf20","aim_sat","flat") else "unsat",
                                path=path,blob=blob,size=int(size)))
    chosen=[c for g in GROUPS for c in sorted(selected[g],key=lambda x:x["blob"],reverse=True)[:4]]
    assert len(chosen)==24 and chosen==m["cases"]
    def key(n,f):return (n,tuple(sorted({tuple(sorted(set(q))) for q in f if not any(-x in q for x in q)})))
    historical=set()
    for c in excluded.values():
        n,f=corpus.parse_dimacs(corpus.read_case(root,c));historical.add(key(n,f))
    seen=set();collisions=[]
    for c in chosen:
        n,f=corpus.parse_dimacs(corpus.read_case(root,c));k=key(n,f)
        if k in historical or k in seen:collisions.append(c["path"])
        seen.add(k)
    return m,collisions


def worker():
    a=json.load(sys.stdin);n,f,lib,policy,plan,arm=(a[k] for k in ("n","f","library","policy","plan","arm"))
    start=time.perf_counter_ns()
    try:
        if arm=="candidate":p=candidate.solve(n,f,lib,steps=STEPS,seconds=SECONDS)
        elif arm=="previous":p=previous.solve(n,f,lib,steps=STEPS,seconds=SECONDS)
        elif arm=="bucket":p=bucket.attempt(n,f,STEPS,SECONDS)
        elif arm=="main_portfolio":p=main_portfolio.solve(n,f,policy,plan,total=STEPS,seconds=SECONDS)
        elif arm=="glucose4":p=corpus.glucose(n,f)
        else:raise ValueError("unknown arm")
        out={"payload":p,"resource":None}
    except (Exhausted,MemoryError) as e:
        out={"payload":None,"resource":type(e).__name__}
    out["solver_ns"]=time.perf_counter_ns()-start
    print(json.dumps(out,separators=(",",":")))


def hard_limits():
    resource.setrlimit(resource.RLIMIT_AS,(MEMORY,MEMORY))
    resource.setrlimit(resource.RLIMIT_CPU,(WALL,WALL))
    os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})


def replay(n,f,lib,policy,plan,arm,p):
    if arm=="candidate":audit_candidate(n,f,lib,p)
    elif arm=="previous":audit_previous(n,f,lib,p)
    elif arm=="bucket":
        t={k:v for k,v in p.items() if k!="proof"}|{"certificate":p["proof"]}
        audit_bucket(n,f,t,STEPS)
    elif arm=="main_portfolio":
        assert p["total_steps"]==STEPS and p["seconds"]==SECONDS
        main_portfolio.verify(n,f,policy,plan,p)
    elif arm=="glucose4":
        if p["decision"]=="sat":model(n,f,p["certificate"])
        else:corpus.verify_external(n,f,p,Budget(seconds=15,max_steps=20_000_000,max_cells=200_000))
    else:raise ValueError("unknown arm")
    if arm!="glucose4":
        assert type(p["work_steps"]) is int and 0<=p["work_steps"]<=STEPS


def measure(n,f,lib,policy,plan,arm,expected):
    data=json.dumps(dict(n=n,f=f,library=lib,policy=policy,plan=plan,arm=arm))
    start=time.perf_counter_ns()
    try:
        proc=subprocess.run([sys.executable,str(Path(__file__).resolve()),"--worker"],input=data,text=True,
                            capture_output=True,timeout=WALL,preexec_fn=hard_limits)
    except subprocess.TimeoutExpired:
        return dict(status="wall_timeout",decision="unknown",claimed="unknown",payload=None,wall_ns=time.perf_counter_ns()-start,solver_ns=None,replay_ns=None)
    wall=time.perf_counter_ns()-start
    if proc.returncode in (-signal.SIGKILL,-signal.SIGXCPU):
        return dict(status="process_resource",decision="unknown",claimed="unknown",payload=None,wall_ns=wall,solver_ns=None,replay_ns=None)
    if proc.returncode:raise RuntimeError(proc.stderr[-3000:])
    if len(proc.stdout)>MAX_REPORT:raise ValueError("worker output cap")
    obj=json.loads(proc.stdout);p=obj["payload"]
    if p is None:
        assert obj["resource"] in ("MemoryError","Exhausted")
        return dict(status="process_resource",decision="unknown",claimed="unknown",payload=None,wall_ns=wall,solver_ns=obj["solver_ns"],replay_ns=None)
    d=p["decision"];assert d in ("unknown",expected)
    start=time.perf_counter_ns()
    try:
        replay(n,f,lib,policy,plan,arm,p)
        status="replayed" if d!="unknown" else "solver_unknown";credited=d
    except Exhausted:
        status="replay_exhausted";credited="unknown"
    return dict(status=status,decision=credited,claimed=d,payload=p,wall_ns=wall,solver_ns=obj["solver_ns"],replay_ns=time.perf_counter_ns()-start)


def summary(rows):
    out={}
    for arm in ARMS:
        total=Counter();strata={g:Counter() for g in GROUPS};walls=[];solves=[];replays=[]
        for row in rows:
            rr=row["arms"][arm];ds=[r["decision"] for r in rr];c=strata[row["case"]["group"]]
            for q in (total,c):
                q["cases"]+=1;q["all_repeats_decided"]+=all(d!="unknown" for d in ds)
                q["any_repeat_decided"]+=any(d!="unknown" for d in ds)
                q["unstable"]+=len(set(ds))>1
                for r in rr:
                    q["run_"+r["decision"]]+=1;q["status_"+r["status"]]+=1
                    if arm!="glucose4" and r["payload"] is not None:q["reported_work"]+=r["payload"]["work_steps"]
            walls.append(statistics.median(r["wall_ns"] for r in rr))
            if all(r["solver_ns"] is not None for r in rr):solves.append(statistics.median(r["solver_ns"] for r in rr))
            if all(r["replay_ns"] is not None for r in rr):replays.append(statistics.median(r["replay_ns"] for r in rr))
        out[arm]={"counts":dict(total),"strata":{g:dict(c) for g,c in strata.items()},
                  "sum_case_median_wall_ns":sum(walls),"sum_case_median_solver_ns":sum(solves),
                  "solver_median_cases":len(solves),"sum_case_median_replay_ns":sum(replays),"replay_median_cases":len(replays)}
    return out


def run(root,source,scheduler,failures):
    audit_v13(source,scheduler,failures);policy,plan=train(source),failures["selected_plan"]
    lib=[record(h) for h in (9,7,4,10,2,8,5,3,6)];assert digest(lib)==LIBRARY_HASH
    m,collisions=selection(root)
    r={"manifest":m,"normalized_external_collisions":collisions,"library":lib,
       "upstream":[digest(x) for x in (source,scheduler,failures)],"rows":[],
       "envelope":{"steps":STEPS,"cooperative_seconds":SECONDS,"hard_wall_seconds":WALL,"hard_cpu_seconds":WALL,"address_space_bytes":MEMORY,"cores":1,"repeats":REPEATS}}
    for i,c in enumerate(m["cases"]):
        n,f=corpus.parse_dimacs(corpus.read_case(root,c));row={"case":c,"n":n,"m":len(f),"arms":{a:[] for a in ARMS}}
        for rep in range(REPEATS):
            offset=(i+rep)%len(ARMS)
            for arm in ARMS[offset:]+ARMS[:offset]:
                row["arms"][arm].append(measure(n,f,lib,policy,plan,arm,c["expected"]))
        r["rows"].append(row)
    r["summary"]=summary(r["rows"])
    return r


def audit(root,source,scheduler,failures,r):
    audit_v13(source,scheduler,failures);policy,plan=train(source),failures["selected_plan"]
    m,collisions=selection(root);assert r["manifest"]==m and r["normalized_external_collisions"]==collisions
    assert digest(r["library"])==LIBRARY_HASH and r["upstream"]==[digest(x) for x in (source,scheduler,failures)]
    assert r["envelope"]=={"steps":STEPS,"cooperative_seconds":SECONDS,"hard_wall_seconds":WALL,"hard_cpu_seconds":WALL,"address_space_bytes":MEMORY,"cores":1,"repeats":REPEATS}
    assert len(r["rows"])==24
    positive=Counter();reference=0
    for c,row in zip(m["cases"],r["rows"]):
        assert row["case"]==c and set(row["arms"])==set(ARMS)
        n,f=corpus.parse_dimacs(corpus.read_case(root,c));assert (n,len(f))==(row["n"],row["m"])
        for arm,rr in row["arms"].items():
            assert len(rr)==REPEATS
            for a in rr:
                assert a["decision"] in ("unknown",c["expected"]) and a["claimed"] in ("unknown",c["expected"])
                assert type(a["wall_ns"]) is int and a["wall_ns"]>=0
                p=a["payload"];s=a["status"]
                if p is None:
                    assert s in ("wall_timeout","process_resource") and a["decision"]==a["claimed"]=="unknown"
                else:
                    assert p["decision"]==a["claimed"] and s in ("replayed","solver_unknown","replay_exhausted")
                    if s=="replay_exhausted":assert a["decision"]=="unknown"
                    else:
                        replay(n,f,r["library"],policy,plan,arm,p)
                        assert a["decision"]==a["claimed"] and (s=="replayed")== (a["decision"]!="unknown")
                    if a["decision"]!="unknown":positive[arm]+=1
        reference+=any(a["status"]=="replayed" for a in row["arms"]["glucose4"])
    assert r["summary"]==summary(r["rows"])
    return {"cases":24,"reports":24*REPEATS*len(ARMS),"replayed_positive_occurrences":dict(positive),
            "compiled_reference_cases":reference,"normalized_external_collisions":collisions,"summary":r["summary"],
            "scope":"frozen external development evaluation; candidate/previous/bucket standalone independent checker; full main repository replay; compiled independent repository DRUP/model replay; timing not authenticated"}


def main():
    if "--worker" in sys.argv:worker();return
    p=argparse.ArgumentParser()
    for x in ("corpus","benchmark","scheduler","failures"):p.add_argument("--"+x,type=Path,required=True)
    mode=p.add_mutually_exclusive_group(required=True);mode.add_argument("--report",type=Path);mode.add_argument("--audit",type=Path)
    a=p.parse_args();source,scheduler,failures=(json.loads(x.read_text()) for x in (a.benchmark,a.scheduler,a.failures))
    if a.report:
        r=run(a.corpus,source,scheduler,failures);a.report.write_text(json.dumps(r,sort_keys=True))
    else:
        assert a.audit.stat().st_size<=MAX_REPORT;r=json.loads(a.audit.read_text());print(json.dumps(audit(a.corpus,source,scheduler,failures,r),sort_keys=True,indent=2))


if __name__=="__main__":main()
