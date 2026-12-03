"""Frozen comparison of protected-reserve static and adaptive inference scheduling."""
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
from remetheon.research.pnp_guarded_paths import solve as guarded,verify_recipe as verify_guarded,GUARD_CAP
from remetheon.research.pnp_budget_scheduler import solve,verify as verify_schedule,POLICIES
from remetheon.research.pnp_guarded_paths_frontier import splits as previous_splits,controls as guarded_controls
from remetheon.research.pnp_structural_kernel import Budget,two_sat
from remetheon.research.pnp_implication_paths_frontier import controls as path_controls
from remetheon.research.pnp_composite_paths_frontier import controls as composite_controls
from remetheon.research.pnp_evidence_benchmark import digest
from remetheon.research.pnp_abstraction_frontier import bytesize

SEED=171803
ARMS=("library","guarded")+POLICIES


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
    corpus["earlier_orbit_pools"]=[c for seed in (171203,171303,171403,171503,171603,171703) for c in generate(seed,96)]
    corpus["guarded_controls"]=guarded_controls()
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
    _,previous,_=previous_splits(source,failures,v17)
    return old["training"],{"fresh":chosen,"retrospective":previous["fresh"]},manifest


def evaluate(c,index):
    n,f=c["n"],c["clauses"]
    outcomes={}
    offset=int(case_key(c)[:8],16)%len(ARMS)
    for a in ARMS[offset:]+ARMS[:offset]:
        b=budget()
        start=perf_counter()
        if a=="library":
            r=reuse(n,f,index,b,shared_replay=True)
        elif a=="guarded":
            r=guarded(n,f,b)
        else:
            r=solve(n,f,index,b,policy=a)
        r.update(work=b.steps,seconds=perf_counter()-start)
        if r["status"]=="verified":
            start=perf_counter()
            independent_replay(n,f,r["proof"])
            r.update(check_seconds=perf_counter()-start,proof_bytes=bytesize(r["proof"]))
        outcomes[a]=r
    sat=oracle(n,f)
    if sat and any(r["status"]=="verified" for r in outcomes.values()):
        raise AssertionError("false refutation")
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
            out["arms"][a]["guard_units"]=sum(v["guard_units"] for v in values)
        if a in POLICIES:
            out["arms"][a].update(routes=dict(Counter(v["recipe"]["kind"] for v in hits)),
                    first_library=dict(Counter(v["order"][0] for v in values if v["order"])),
                    phase_work={p:sum(t["work"] for v in values for t in v["attempts"] if t["route"]==p)
                                for p in ("prefix","schema","plan","raw","augmented")},
                    replay_work=sum(v.get("replay_work",0) for v in values))
    for x,y in (("library","adaptive"),("guarded","adaptive"),("raw_first","adaptive"),
                ("augmented_first","adaptive"),("raw_first","augmented_first")):
        pairs=[(r["arms"][x]["status"]=="verified",r["arms"][y]["status"]=="verified") for r in rows]
        out["paired"][x+" -> "+y]={"gain":sum(not a and b for a,b in pairs),
                                       "loss":sum(a and not b for a,b in pairs),
                                       "both":sum(a and b for a,b in pairs)}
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
    return {"schema":"mathos-pnp-budget-scheduler-frontier/1","seed":SEED,"step_cap":STEPS,
            "upstream":[digest(x) for x in (source,scheduler,failures,v17)],
            "training":trained,"lineage":lineage,"library_sha256":frozen,"orbit_manifest":manifest,
            "library_size":len(index.templates),"refinement":decisions,
            "data":data,"summary":summarize(data),"universal_obligation":"unresolved",
            "novel_theorem_verified":False,"p_equals_np_established":False,"p_not_equals_np_established":False}


def audit(source,scheduler,failures,v17,r):
    audit_v17(source,scheduler,failures,v17)
    if (r["schema"]!="mathos-pnp-budget-scheduler-frontier/1" or r["seed"]!=SEED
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
            sat=oracle(n,f)
            if row["reference_sat"] is not sat or set(row["arms"])!=set(ARMS):
                raise ValueError("reference mismatch")
            for a,v in row["arms"].items():
                if type(v["work"]) is not int or not 0<=v["work"]<=STEPS:
                    raise ValueError("work cap")
                if a!="library" and (type(v["guard_units"]) is not int or not 0<=v["guard_units"]<=GUARD_CAP):
                    raise ValueError("guard count")
                if a in POLICIES:
                    attempts=v["attempts"]
                    order=tuple(v["order"])
                    planned=v["features"]
                    if v["policy"]!=a or v["initial"]!=STEPS or v["reserve"]!=STEPS//8:
                        raise ValueError("scheduler configuration")
                    if order:
                        if (not isinstance(planned,dict) or set(planned)!={"new_units","new_cores"}
                                or any(type(k) is not int or k<0 for k in planned.values())):
                            raise ValueError("bad policy features")
                        prefer=a=="augmented_first" or (a=="adaptive" and planned["new_cores"]>0 and planned["new_units"]>0)
                        expected=(("augmented","raw") if prefer else ("raw","augmented")) if v["guard_units"] else ("raw",)
                        if order!=expected:
                            raise ValueError("policy order")
                    elif planned is not None:
                        raise ValueError("unexpected policy features")
                    routes=[t["route"] for t in attempts]
                    allowed=("prefix","schema","plan")+order
                    if routes!=list(allowed[:len(routes)]):
                        raise ValueError("phase order")
                    used=0
                    for j,t in enumerate(attempts):
                        remaining=STEPS-v["reserve"]-used
                        expected=min(remaining,STEPS//8) if j<2 else (remaining if j==2 else max(1,remaining//(len(order)-(j-3))))
                        if (type(t["quota"]) is not int or t["quota"]!=expected
                                or type(t["work"]) is not int or not 0<=t["work"]<=t["quota"]):
                            raise ValueError("phase quota")
                        used+=t["work"]
                    replay=v.get("replay_work",0)
                    if type(replay) is not int or replay<0 or used+replay!=v["work"] or used>STEPS-v["reserve"]:
                        raise ValueError("work accounting")
                if v["status"]=="verified":
                    if a=="library":
                        proof=reconstruct(n,f,index,v["transfers"],budget())
                    elif a=="guarded":
                        if v["recipe"]["mode"]!="guarded":
                            raise ValueError("arm mismatch")
                        proof=verify_guarded(n,f,v["recipe"],budget())
                    else:
                        kind=v["recipe"]["kind"]
                        if not v["attempts"] or v["attempts"][-1]["route"]!=kind or v["attempts"][-1]["status"]!="verified":
                            raise ValueError("successful route mismatch")
                        if kind in ("schema","augmented") and len(v["recipe"]["prefix"])!=v["guard_units"]:
                            raise ValueError("guard provenance mismatch")
                        proof=verify_schedule(n,f,index,v["recipe"],budget())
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
