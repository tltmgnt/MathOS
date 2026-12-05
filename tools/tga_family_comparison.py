"""Fresh synthetic end-to-end TGA family comparison, not external validation."""
import argparse
import hashlib
import importlib.metadata
import json
from pathlib import Path
import random
import time

from remetheon.proof_analysis.gap_analysis import Claim
from remetheon.proof_analysis import tga_engine as engine
from remetheon.proof_analysis.recursive_gaps import analyze_recursive
from tools import tga_dual_certificate as check
from tools import tga_improvement_agent as agent

ROOT=agent.ROOT
SEED=7120601
MAX_LEAVES=12
MAX_QUERIES=4097
MAX_ORACLE_WORK=10_000_000
CONFLICT_LIMIT=100_000


class ReferenceLimit(RuntimeError):
    pass


def require(ok,message):
    if not ok:
        raise ValueError(message)


def derived(*routes):
    return Claim("derived","derived",tuple(tuple(r) for r in routes))


def fixtures():
    rng=random.Random(SEED)
    for group in ("layered","recursive","overlap","pair_product"):
        for i in range(16):
            n=(8+2*(i%3)) if group=="pair_product" else 8+i%5
            leaves=[f"x{j:02d}" for j in range(n)]
            g={x:Claim(x,"open") for x in leaves}
            g["external"]=Claim("external","established_external")
            recursive=group=="recursive"
            if group in ("layered","recursive"):
                keys=[f"d{j:02d}" for j in range(8)]
                for j,k in enumerate(keys):
                    pool=leaves+keys[:j]+(["external"] if i%4==0 else [])
                    if recursive:
                        pool=leaves+keys+["external"]
                    routes=[tuple(rng.sample(pool,rng.randint(1,3))) for _ in range(3)]
                    if recursive:
                        routes.append((keys[(j+1)%len(keys)],))
                    g[k]=derived(*routes)
                # A nontrivial conjunction at the root; some recursive cases
                # contain an additional ungrounded component.
                g["target"]=derived((keys[0],keys[3],keys[7]),(keys[2],keys[5]))
                if recursive and i%4==0:
                    g["cycle-a"]=derived(("cycle-b",))
                    g["cycle-b"]=derived(("cycle-a",))
                    g["target"]=derived(("cycle-a",), (keys[0],keys[3],keys[7]))
            elif group=="overlap":
                keys=[]
                for j in range(5):
                    k=f"r{j}"
                    common=leaves[j%n]
                    routes=[(common,*rng.sample([x for x in leaves if x!=common],2))
                            for _ in range(3)]
                    g[k]=derived(*routes)
                    keys.append(k)
                g["target"]=derived(tuple(keys[:3]),tuple(keys[2:]),tuple(keys[::2]))
            else:
                keys=[]
                for j in range(n//2):
                    k=f"p{j}"
                    g[k]=derived((leaves[2*j],),(leaves[2*j+1],))
                    keys.append(k)
                if i%2:
                    g["target"]=derived(tuple(keys),(leaves[0],leaves[-1]))
                else:
                    g["target"]=derived(tuple(keys))
            yield f"{group}-{i:02d}",group,g,"target",recursive


def order(family):
    return sorted((sorted(x) for x in family),key=lambda x:(len(x),x))


def bit_oracle(graph,target):
    """Evaluate all selections at once with bit-parallel synchronous closure."""
    leaves=sorted(k for k,v in graph.items() if v.state=="open")
    n=len(leaves)
    require(n<=MAX_LEAVES,"truth table dimension")
    count=1<<n
    full=(1<<count)-1
    known={k:full if v.state=="established_external" else 0 for k,v in graph.items()}
    for j,k in enumerate(leaves):
        known[k]=sum(1<<mask for mask in range(count) if mask&(1<<j))
    for _ in range(len(graph)+1):
        following=dict(known)
        for k,v in graph.items():
            for route in v.routes:
                mask=full
                for dep in route:
                    mask &= known[dep]
                following[k] |= mask
        if following==known:
            break
        known=following
    else:
        raise ValueError("bit oracle failed to stabilize")
    target_bits=known[target]
    is_true=lambda mask: bool((target_bits>>mask)&1)
    cs,bs=[],[]
    universe=count-1
    for mask in range(count):
        members=[j for j in range(n) if mask&(1<<j)]
        if is_true(mask) and all(not is_true(mask^(1<<j)) for j in members):
            cs.append([leaves[j] for j in members])
        enabled=universe^mask
        if not is_true(enabled) and all(is_true(enabled|(1<<j)) for j in members):
            bs.append([leaves[j] for j in members])
    return {"completions":order(cs),"blockers":order(bs),"assignments":count,
            "closing_assignments":target_bits.bit_count()}


def sat_enumerate(graph,target,*,max_queries=MAX_QUERIES):
    """Independent region enumeration with a SAT oracle and direct closure.

    Each model of the accumulated exclusions is an uncovered selection.
    Minimize a closing selection, or minimize its withheld complement.
    No calls to the TGA antichain engine, hitting-set or queue closure.
    """
    from pysat.solvers import Glucose4
    leaves=sorted(k for k,v in graph.items() if v.state=="open")
    n=len(leaves)
    require(n<=MAX_LEAVES and 1<=max_queries<=MAX_QUERIES,"enumerator limits")
    universe=set(leaves)
    ids={x:i+1 for i,x in enumerate(leaves)}
    seeds={k for k,v in graph.items() if v.state=="established_external"}
    rules=[(k,set(route)) for k,v in graph.items() for route in v.routes]
    work=queries=closures=0
    cache={}
    def closes(enabled):
        nonlocal work,closures
        key=frozenset(enabled)
        if key in cache:
            return cache[key]
        closures+=1
        known=seeds|set(key)
        for _ in range(len(graph)+1):
            new=set(known)
            for head,route in rules:
                work+=1+len(route)
                if work>MAX_ORACLE_WORK:
                    raise ReferenceLimit("reference closure work limit")
                if route<=known:
                    new.add(head)
            if new==known:
                cache[key]=target in known
                return cache[key]
            known=new
        raise ValueError("reference closure failed to stabilize")
    completions,blockers=[],[]
    # Declare every selection variable using tautologies; these impose no constraint.
    with Glucose4(bootstrap_with=[[j,-j] for j in range(1,n+1)]) as solver:
        while True:
            if queries>=max_queries:
                raise ReferenceLimit("reference query limit")
            queries+=1
            solver.conf_budget(CONFLICT_LIMIT)
            verdict=solver.solve_limited(expect_interrupt=True)
            if verdict is None:
                raise ReferenceLimit("reference SAT conflict limit")
            if verdict is False:
                stats=solver.accum_stats()
                break
            selected={leaves[v-1] for v in (solver.get_model() or []) if 1<=v<=n}
            require(not any(set(x)<=selected for x in completions)
                    and not any(set(x)<=universe-selected for x in blockers),
                    "SAT returned covered selection")
            if closes(selected):
                minimum=set(selected)
                for x in sorted(selected):
                    if closes(minimum-{x}):
                        minimum.remove(x)
                completions.append(sorted(minimum))
                solver.add_clause([-ids[x] for x in sorted(minimum)])
            else:
                withheld=universe-selected
                minimum=set(withheld)
                for x in sorted(withheld):
                    if not closes(universe-(minimum-{x})):
                        minimum.remove(x)
                blockers.append(sorted(minimum))
                solver.add_clause([ids[x] for x in sorted(minimum)])
    return {"completions":order(completions),"blockers":order(blockers),
            "queries":queries,"closure_evaluations":closures,"closure_work":work,"solver_stats":stats}


def candidate(graph,target,recursive):
    if recursive:
        result=analyze_recursive(graph,target)
        metrics={k:result[k] for k in ("rounds","work_units")}
    else:
        result,metrics=engine.solve(graph,target)
    cs=result["minimal_completion_sets"]
    return {"completions":cs,"blockers":engine.minimal_blockers(cs),"completion_metrics":metrics}


def evaluate(name,group,graph,target,recursive):
    reference=bit_oracle(graph,target)
    families={key:reference[key] for key in ("completions","blockers")}
    graph_data={k:{"label":v.label,"note":v.note,"state":v.state,"routes":v.routes}
                for k,v in sorted(graph.items())}
    record={"case":name,"group":group,"graph":graph_data,"target":target,"recursive":recursive,
            "graph_sha256":check.digest(graph_data),"oracle":reference}
    for method,fn in (("candidate",lambda:candidate(graph,target,recursive)),
                      ("sat_reference",lambda:sat_enumerate(graph,target))):
        start=time.perf_counter_ns()
        result={"status":"UNKNOWN","verified":False}
        try:
            got=fn()
        except (engine.ResourceLimitError,ReferenceLimit) as exc:
            result["reason"]=str(exc)
        else:
            require({k:got[k] for k in families}==families,"family mismatch: "+name+"/"+method)
            result.update(status="EXACT",**got)
        result["enumeration_ns"]=time.perf_counter_ns()-start
        if result["status"]=="EXACT":
            start=time.perf_counter_ns()
            try:
                result["dual_verification"]=check.verify(graph,target,result["completions"],result["blockers"])
                result["verified"]=True
            except check.VerificationLimitError as exc:
                result["reason"]=str(exc)
            result["verification_ns"]=time.perf_counter_ns()-start
        record[method]=result
    return record


def run(output):
    current=agent.subject()
    require(importlib.metadata.version("python-sat")=="1.8.dev24","comparator version")
    output=output.resolve()
    require(output.is_relative_to(ROOT/"artifacts"),"output path")
    output.mkdir(parents=True,exist_ok=False)
    rows=[]
    try:
        with (output/"cases.jsonl").open("w",encoding="utf-8") as stream:
            for fixture in fixtures():
                row=evaluate(*fixture)
                rows.append(row)
                stream.write(json.dumps(row,sort_keys=True,allow_nan=False)+"\n")
                stream.flush()
        require(len(rows)==len({r["case"] for r in rows})==64,"fixture coverage")
        groups={}
        for group in sorted({r["group"] for r in rows}):
            selected=[r for r in rows if r["group"]==group]
            groups[group]={"cases":len(selected),"oracle_assignments":sum(r["oracle"]["assignments"] for r in selected)}
            for method in ("candidate","sat_reference"):
                entries=[r[method] for r in selected]
                groups[group][method]={"verified":sum(r["verified"] for r in entries),
                    "uncredited":sum(not r["verified"] for r in entries),
                    "enumeration_ns":sum(r["enumeration_ns"] for r in entries),
                    "verification_ns":sum(r.get("verification_ns",0) for r in entries)}
        require(agent.subject()==current,"source changed")
        summary={"schema":"remetheon.tga.family-comparison/1","subject":current,"seed":SEED,
            "case_count":len(rows),"groups":groups,"candidate_limits":vars(engine.Limits()),
            "dual_limits":vars(check.Limits()),"reference_limits":{"max_queries":MAX_QUERIES,
            "max_closure_work":MAX_ORACLE_WORK,"conflicts_per_query":CONFLICT_LIMIT},
            "scope":"fresh synthetic complete-family comparison, finite authored routes",
            "equal_budget":False,"independent_curated_external_graphs":False,
            "independent_scientific_acceptance":False,"perfect_rating_earned":False,"release_disposition":"HOLD"}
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
    p.add_argument("--output",type=Path,required=True)
    run(p.parse_args().output)
