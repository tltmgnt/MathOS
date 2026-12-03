"""Frozen lab plans and complete matched pilot reports (R16/R17).

Finite experimental budgets are evaluation conditions, not mathematical
limits. Registration metadata is declared, not authenticated. The
visible pilot cannot establish performance on independent unseen cases.
"""
import argparse
import json
import platform
import re
import subprocess
import sys
import time
from pathlib import Path
from remetheon.memory.theorem_memory import _digest, _json
from mathos.research import domain_router as router

ARMS=("native_replay","envelope_replay")
METRICS=("matched_fraction_all_cases","paired_match_difference","outcome_counts",
         "elapsed_wall_seconds","declared_preparation_seconds")
DOMAINS={"pnp","riemann","navier_stokes","bsd","hodge","yang_mills","poincare"}


def require(ok,message):
    if not ok:
        raise ValueError(message)


def validate_plan(plan):
    require(type(plan) is dict and set(plan)=={"version","study","scope","hypothesis",
            "arms","budget","metrics","analysis","seed","preparation","registration"},
            "invalid plan fields")
    require(plan["version"]=="mathos-lab-plan/v1" and
            plan["scope"] in ("visible_pilot","external_candidate") and
            all(type(plan[k]) is str and plan[k].strip() for k in ("study","hypothesis","analysis"))
            and plan["arms"]==list(ARMS) and plan["metrics"]==list(METRICS)
            and type(plan["seed"]) is int,"invalid plan")
    b=plan["budget"]
    require(type(b) is dict and set(b)=={"wall_seconds_per_case_arm","work_cap","check_cap"}
            and all(type(v) is int and v>0 for v in b.values()),"invalid budget")
    p=plan["preparation"]
    require(type(p) is dict and set(p)=={"seconds","notes"} and
            (p["seconds"] is None or type(p["seconds"]) is int and p["seconds"]>=0)
            and type(p["notes"]) is str and p["notes"].strip(),"invalid preparation")
    r=plan["registration"]
    require(type(r) is dict and set(r)=={"reference","status"} and
            type(r["reference"]) is str and r["reference"].strip() and
            r["status"] in ("draft","declared_registered"),"invalid registration metadata")
    if plan["scope"]=="external_candidate":
        require(r["status"]=="declared_registered","external run requires registration reference")
    return plan


def validate_corpus(rows):
    require(type(rows) is list and bool(rows),"empty corpus")
    ids,targets=set(),set()
    for row in rows:
        require(type(row) is dict and set(row)=={"id","obligation","expected"}
                and type(row["id"]) is str and row["id"].strip(),"invalid case")
        target=router.obligation_id(row["obligation"])
        require(row["id"] not in ids and target not in targets,"duplicate case or obligation")
        router._data(row["expected"])
        ids.add(row["id"]);targets.add(target)
    return rows


def freeze(plan,rows,source_sha):
    validate_plan(plan);validate_corpus(rows)
    if plan["scope"]=="external_candidate":
        require({r["obligation"]["domain"] for r in rows}==DOMAINS,
                "external candidate corpus must cover all seven domains")
    require(type(source_sha) is str and re.fullmatch(r"[0-9a-f]{40}",source_sha),
            "invalid source SHA")
    body={"version":"mathos-lab-freeze/v1","plan":plan,"corpus_sha256":_digest(rows),
          "case_count":len(rows),"source_sha":source_sha}
    body=json.loads(_json(body))
    return {**body,"id":_digest(body)}


def _worker(body,arm,budget,source_sha):
    from remetheon.proof_analysis.research_cost import limit_discovery_cost,charge_check,charge_work
    from remetheon.proof_analysis.tga_engine import ResourceLimitError
    from mathos.research.evidence_contracts import claim,evidence,replay
    try:
        with limit_discovery_cost(work_cap=budget["work_cap"],check_cap=budget["check_cap"]) as allowance:
            charge_work(1)
            candidate=router.compute(body)
            if arm=="native_replay":
                charge_check()
                checked=router.verify(body,candidate)
                result={"status":"rejected","observation":None} if checked is None else {
                    "status":"resolved" if checked["resolved"] else "inconclusive",
                    "observation":checked["observation"]}
            elif arm=="envelope_replay":
                c=claim("domain",body,source_sha=source_sha)
                e=evidence(c,candidate)
                r=replay(c,e,work_cap=budget["work_cap"],check_cap=budget["check_cap"])["result"]
                result={"status":r["status"],"observation":r["observation"]}
            else:
                raise ValueError("unknown arm")
            return {**result,"usage":allowance.snapshot()}
    except ResourceLimitError:
        return {"status":"deferred","observation":None}


def invoke(body,arm,budget,source_sha):
    """Isolate each arm and enforce its wall-clock timeout in a subprocess."""
    start=time.monotonic_ns()
    try:
        proc=subprocess.run([sys.executable,"-m","mathos.research.lab_evaluation","worker"],
            input=_json({"body":body,"arm":arm,"budget":budget,"source_sha":source_sha}),
            capture_output=True,text=True,timeout=budget["wall_seconds_per_case_arm"])
        if proc.returncode:
            result={"status":"error","observation":None,"diagnostic":proc.stderr[-4000:]}
        else:
            result=json.loads(proc.stdout)
            if type(result) is not dict or result.get("status") not in (
                    "resolved","inconclusive","rejected","deferred","unavailable"):
                raise ValueError("invalid worker response")
    except subprocess.TimeoutExpired:
        result={"status":"timeout","observation":None}
    except (ValueError,OSError) as exc:
        result={"status":"error","observation":None,"diagnostic":str(exc)}
    return {**result,"elapsed_wall_ns":time.monotonic_ns()-start}


def run(frozen,rows,*,source_sha,runner=invoke):
    require(type(frozen) is dict and "plan" in frozen,"invalid frozen plan")
    require(_json(frozen)==_json(freeze(frozen["plan"],rows,source_sha)),
            "frozen input mismatch")
    plan=frozen["plan"]
    events=[]
    for index,row in enumerate(rows):
        order=ARMS if (index+plan["seed"])%2==0 else ARMS[::-1]
        for arm in order:
            # Expected observations are intentionally not passed to the worker.
            result=runner(json.loads(_json(row["obligation"])),arm,plan["budget"],source_sha)
            matched=result["status"]=="resolved" and _json(result["observation"])==_json(row["expected"])
            events.append({"case":row["id"],"domain":row["obligation"]["domain"],"arm":arm,
                           "expected":row["expected"],"matched":matched,"result":result})
    stats={}
    for arm in ARMS:
        chosen=[e for e in events if e["arm"]==arm]
        counts={}
        for e in chosen:
            status="matched" if e["matched"] else ("mismatch" if e["result"]["status"]=="resolved"
                                                  else e["result"]["status"])
            counts[status]=counts.get(status,0)+1
        stats[arm]={"matched":sum(e["matched"] for e in chosen),"total":len(rows),
                    "outcome_counts":counts,"elapsed_wall_ns":sum(e["result"]["elapsed_wall_ns"] for e in chosen)}
    by_case={(e["case"],e["arm"]):e for e in events}
    discordant=[r["id"] for r in rows if
                by_case[r["id"],ARMS[0]]["matched"]!=by_case[r["id"],ARMS[1]]["matched"]]
    outcome_disagreements=[r["id"] for r in rows if
        _json({k:by_case[r["id"],ARMS[0]]["result"][k] for k in ("status","observation")})
        !=_json({k:by_case[r["id"],ARMS[1]]["result"][k] for k in ("status","observation")})]
    body={"version":"mathos-lab-report/v1","frozen_plan":frozen["id"],"source_sha":source_sha,
          "scope":plan["scope"],"independent_held_out_verified":False,
          "registration_authenticated":False,"preparation":plan["preparation"],
          "environment":{"python":platform.python_version(),"platform":platform.platform()},
          "summary":stats,"paired_match_difference":{"numerator":stats[ARMS[1]]["matched"]-stats[ARMS[0]]["matched"],
          "denominator":len(rows)},"discordant_cases":discordant,
          "outcome_disagreements":outcome_disagreements,
          "uncertainty":"Descriptive fixed-corpus counts only; no population or independence inference.",
          "events":events}
    return {**body,"id":_digest(body)}


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="command",required=True)
    sub.add_parser("worker")
    f=sub.add_parser("freeze")
    f.add_argument("--plan",type=Path,required=True)
    f.add_argument("--corpus",type=Path,required=True)
    f.add_argument("--source-sha",required=True)
    r=sub.add_parser("run")
    r.add_argument("--frozen",type=Path,required=True)
    r.add_argument("--corpus",type=Path,required=True)
    r.add_argument("--source-sha",required=True)
    c=sub.add_parser("pilot-corpus")
    args=p.parse_args(argv)
    def load(path):
        return json.loads(path.read_text(encoding="utf-8"))
    if args.command=="worker":
        result=_worker(**json.load(sys.stdin))
    elif args.command=="pilot-corpus":
        from mathos.research.deterministic_regression import cases
        result=cases()
    elif args.command=="freeze":
        result=freeze(load(args.plan),load(args.corpus),args.source_sha)
    else:
        result=run(load(args.frozen),load(args.corpus),source_sha=args.source_sha)
    print(json.dumps(result,indent=2,sort_keys=True))
    return 0


if __name__=="__main__":
    raise SystemExit(main())
