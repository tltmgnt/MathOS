"""Guarded-path schema versus one-wave closure, composite and finite library."""
import argparse
from collections import Counter
import json
from pathlib import Path
from time import perf_counter

from remetheon.research.pnp_library_frontier import audit as audit_v17, suite, case_key
from remetheon.research.pnp_library_admission_frontier import (generate, splits as prior_admission,
                                            train, budget, offline_budget, STEPS)
from remetheon.research.pnp_schema_portfolio_frontier import splits as prior_portfolio
from remetheon.research.pnp_implication_paths_frontier import fresh_cases as prior_paths
from remetheon.research.pnp_signed_horn_frontier import fresh as prior_horn
from remetheon.research.pnp_schema_portfolio import verify
from remetheon.research.pnp_library_admission import admit
from remetheon.research.pnp_library_ablation import independent_replay, oracle
from remetheon.research.pnp_proof_library import Index, reuse, reconstruct
from remetheon.research.pnp_library_canonical import compact
from remetheon.research.pnp_library_orbit_split import Registry, select
from remetheon.research.pnp_library_guard_refinement import refine_library
from remetheon.research.pnp_guarded_paths import solve,verify_recipe,GUARD_CAP
from remetheon.research.pnp_structural_kernel import Budget,two_sat
from remetheon.research.pnp_implication_paths_frontier import controls as path_controls
from remetheon.research.pnp_composite_paths_frontier import controls as composite_controls
from remetheon.research.pnp_evidence_benchmark import digest
from remetheon.research.pnp_abstraction_frontier import bytesize

SEED=171603
ARMS=("library","plain","wave","guarded")


def splits(source,failures,v17):
    if failures["seed"]==SEED:
        raise ValueError("seed overlap")
    old=prior_admission(source,failures,v17)
    corpus={}
    corpus["upstream"]=[r["case"] for rows in (source["rows"],failures["training"],
                        failures["evaluation"],v17["training"],v17["discovery"],
                        v17["heldout"],v17["retrospective"]) for r in rows]
    corpus["ablation_adaptive"]=[c for seed in (17103,17203) for c in suite(seed,24)]
    corpus["parameterized_controls"]=prior_paths()+path_controls()+prior_horn()+composite_controls()
    corpus["portfolio"]=[c for cases in prior_portfolio(source,failures,v17).values() for c in cases]
    corpus["admission"]=[c for cases in old.values() for c in cases]
    corpus["selection"]=[c for seed in (17801,17802,17803,17804,17805)
                         for c in generate(seed,24 if seed==17805 else 6)]
    corpus["retrieval"]=[c for seed in (17903,171003,171103) for c in generate(seed,24)]
    corpus["earlier_orbit_pools"]=[c for seed in (171203,171303,171403,171503) for c in generate(seed,96)]
    registry=Registry()
    b=offline_budget()
    for rows in corpus.values():
        for c in rows:
            registry.register(c,b,prior=True)
    manifest={"corpus":{k:{"cases":len(v),"sha256":digest(v)} for k,v in corpus.items()},
              "prior_counts":dict(registry.counts),"prior_registry_sha256":registry.fingerprint(),
              "orbit_cap":registry.cap,"max_active":registry.max_active,"pool_seed":SEED}
    pool=generate(SEED,96)
    chosen,reasons=select(registry,pool,b,per_family=24)
    manifest.update(pool_sha256=digest(pool),pool_cases=len(pool),selection=reasons,
                    final_registry_sha256=registry.fingerprint(),selected_sha256=digest(chosen),
                    screening_work=b.steps)
    return old["training"],{"fresh":chosen,"controls":controls()},manifest


def controls():
    out=[]
    for length in (2,3,8,32):
        f=[]
        v=2
        for g in (1,-1):
            p=v
            v+=1
            for start,end in ((p,-p),(-p,p)):
                middle=list(range(v,v+length-1))
                v+=length-1
                seq=[start]+middle+[end]
                for a,b in zip(seq,seq[1:]):
                    f.append([g,-a,b])
        for sat in (False,True):
            out.append({"id":f"guarded_path_{length}_{int(sat)}","family":"guarded_control",
                        "n":v-1,"clauses":f[:-1] if sat else f,"length":length})
    return out


def reference(c):
    n,f=c["n"],c["clauses"]
    if c["family"]!="guarded_control":
        return oracle(n,f)
    # Independent full restriction to each value of variable 1;
    # unlike the schema, no residual clause may be dropped for width.
    decisions=[]
    for x in (1,-1):
        residual=[tuple(y for y in a if y!=-x) for a in f if x not in a]
        if any(len(a)>2 for a in residual):
            raise ValueError("control is not conditional 2-CNF")
        decisions.append(two_sat(n,residual,Budget(seconds=15,max_steps=4_000_000)))
    return any(decisions)


def evaluate(c,index):
    n,f=c["n"],c["clauses"]
    outcomes={}
    offset=int(case_key(c)[:8],16)%len(ARMS)
    for a in ARMS[offset:]+ARMS[:offset]:
        b=budget()
        start=perf_counter()
        r=reuse(n,f,index,b,shared_replay=True) if a=="library" else solve(n,f,b,mode=a)
        r.update(work=b.steps,seconds=perf_counter()-start)
        if r["status"]=="verified":
            start=perf_counter()
            independent_replay(n,f,r["proof"])
            r.update(check_seconds=perf_counter()-start,proof_bytes=bytesize(r["proof"]))
        outcomes[a]=r
    sat=reference(c)
    if sat and any(r["status"]=="verified" for r in outcomes.values()):
        raise AssertionError("false refutation")
    if c["family"]=="guarded_control" and not sat and outcomes["guarded"]["status"]!="verified":
        raise AssertionError("guarded control failed")
    return {"case":c,"reference_sat":sat,"arms":outcomes}


def summary(rows):
    out={"cases":len(rows),"unsat":sum(not r["reference_sat"] for r in rows),"arms":{},"paired":{}}
    for a in ARMS:
        values=[r["arms"][a] for r in rows]
        hits=[v for v in values if v["status"]=="verified"]
        out["arms"][a]={"verified":len(hits),"statuses":dict(Counter(v["status"] for v in values)),
                         "work":sum(v["work"] for v in values),
                         "seconds":sum(v["seconds"] for v in values),
                         "check_seconds":sum(v["check_seconds"] for v in hits),
                         "proof_bytes":sum(v["proof_bytes"] for v in hits)}
        if a!="library":
            out["arms"][a].update({k:sum(v[k] for v in values)
                                   for k in ("guards_checked","guard_units","prefix_steps")})
    for x in ("library","plain","wave"):
        pairs=[(r["arms"][x]["status"]=="verified",r["arms"]["guarded"]["status"]=="verified") for r in rows]
        out["paired"][x+" -> guarded"]={"gain":sum(not a and b for a,b in pairs),
                                       "loss":sum(a and not b for a,b in pairs),
                                       "both":sum(a and b for a,b in pairs)}
    out["guarded_only"]=sum(r["arms"]["guarded"]["status"]=="verified" and
                            all(r["arms"][a]["status"]!="verified" for a in ARMS[:-1]) for r in rows)
    return out


def summarize(data):
    s={k:summary(v) for k,v in data.items()}
    for f in ("random2","random3","mixed1234"):
        s[f]=summary([r for r in data["fresh"] if r["case"]["family"]==f])
    return s


def snapshot(base,expanded):
    compacted,compaction=compact(expanded,offline_budget())
    refined,refinement=refine_library(compacted,allow_repair=True)
    return Index(refined),{"compaction":compaction,"refinement":refinement}


def run(source,scheduler,failures,v17):
    audit_v17(source,scheduler,failures,v17)
    base=tuple(v17["library"])
    train_cases,cases,manifest=splits(source,failures,v17)
    trained=[train(c,Index(base)) for c in train_cases]
    expanded,lineage=admit(base,trained,offline_budget())
    index,decisions=snapshot(base,expanded)
    frozen=digest(index.templates)
    data={k:[evaluate(c,index) for c in cs] for k,cs in cases.items()}
    if frozen!=digest(index.templates):
        raise AssertionError("library mutation")
    return {"schema":"mathos-pnp-guarded-paths-frontier/1","seed":SEED,"step_cap":STEPS,
            "upstream":[digest(x) for x in (source,scheduler,failures,v17)],
            "training":trained,"lineage":lineage,"library_sha256":frozen,"orbit_manifest":manifest,
            "library_size":len(index.templates),"refinement":decisions,
            "data":data,"summary":summarize(data),"universal_obligation":"unresolved",
            "novel_theorem_verified":False,"p_equals_np_established":False,"p_not_equals_np_established":False}


def audit(source,scheduler,failures,v17,r):
    audit_v17(source,scheduler,failures,v17)
    if (r["schema"]!="mathos-pnp-guarded-paths-frontier/1" or r["seed"]!=SEED
            or r["step_cap"]!=STEPS or r["upstream"]!=[digest(x) for x in (source,scheduler,failures,v17)]
            or r["universal_obligation"]!="unresolved"
            or any(r[k] is not False for k in ("novel_theorem_verified","p_equals_np_established","p_not_equals_np_established"))):
        raise ValueError("metadata mismatch")
    base=tuple(v17["library"])
    train_cases,cases,manifest=splits(source,failures,v17)
    if digest(manifest)!=digest(r["orbit_manifest"]):
        raise ValueError("orbit screening mismatch")
    if digest(train_cases)!=digest([row["case"] for row in r["training"]]):
        raise ValueError("training split")
    for c,row in zip(train_cases,r["training"]):
        v=row["result"]
        if type(v["work"]) is not int or not 0<=v["work"]<=STEPS:
            raise ValueError("training work")
        if v["status"]=="verified":
            proof=verify(c["n"],c["clauses"],Index(base),v["recipe"],budget())
            independent_replay(c["n"],c["clauses"],proof)
            if oracle(c["n"],c["clauses"]) or digest(proof)!=digest(v["proof"]):
                raise ValueError("training certificate")
        elif v["status"] not in ("not_found","resource_exhausted") or any(k in v for k in ("proof","recipe")):
            raise ValueError("uncredited training")
    expanded,lineage=admit(base,r["training"],offline_budget())
    index,decisions=snapshot(base,expanded)
    if (digest(lineage)!=digest(r["lineage"]) or r["library_sha256"]!=digest(index.templates)
            or r["library_size"]!=len(index.templates)
            or digest(decisions)!=digest(r["refinement"])):
        raise ValueError("library lineage")
    if set(r["data"])!=set(cases):
        raise ValueError("split mismatch")
    for k,rows in r["data"].items():
        if digest(cases[k])!=digest([row["case"] for row in rows]):
            raise ValueError("case mismatch")
        for c,row in zip(cases[k],rows):
            n,f=c["n"],c["clauses"]
            sat=reference(c)
            if row["reference_sat"] is not sat or set(row["arms"])!=set(ARMS):
                raise ValueError("reference mismatch")
            for a,v in row["arms"].items():
                if type(v["work"]) is not int or not 0<=v["work"]<=STEPS:
                    raise ValueError("work cap")
                if a!="library":
                    if (any(type(v[k]) is not int or v[k]<0 for k in ("guards_checked","guard_units","prefix_steps"))
                            or not v["guard_units"]<=v["guards_checked"]<=GUARD_CAP
                            or (a=="guarded" and v["prefix_steps"]!=3*v["guard_units"])):
                        raise ValueError("prefix accounting")
                if v["status"]=="verified":
                    if a=="library":
                        proof=reconstruct(n,f,index,v["transfers"],budget())
                    else:
                        if v["recipe"]["mode"]!=a:
                            raise ValueError("arm mismatch")
                        proof=verify_recipe(n,f,v["recipe"],budget())
                    independent_replay(n,f,proof)
                    if (sat or digest(proof)!=digest(v["proof"]) or v["proof_bytes"]!=bytesize(proof)):
                        raise ValueError("proof mismatch")
                elif v["status"] not in ("not_found","transfer_limit","resource_exhausted") or any(
                        k in v for k in ("proof","transfers","recipe")):
                    raise ValueError("uncredited result")
    if r["summary"]!=summarize(r["data"]):
        raise ValueError("aggregate mismatch")
    return True


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("benchmark","scheduler","failures","v17"):
        p.add_argument("--"+k,type=Path,required=True)
    m=p.add_mutually_exclusive_group(required=True)
    m.add_argument("--checkpoint",type=Path)
    m.add_argument("--audit",type=Path)
    a=p.parse_args()
    files=(a.benchmark,a.scheduler,a.failures,a.v17)
    inputs=tuple(json.loads(x.read_text()) for x in files)
    if a.audit:
        audit(*inputs,json.loads(a.audit.read_text()))
        print(json.dumps({"status":"positive_claims_replayed"}))
        return
    if a.checkpoint.resolve() in {x.resolve() for x in files}:
        p.error("cannot overwrite input")
    r=run(*inputs)
    a.checkpoint.write_text(json.dumps(r,indent=2,sort_keys=True))
    print(json.dumps({k:r[k] for k in ("orbit_manifest","library_size","summary")},indent=2))


if __name__=="__main__":
    main()
