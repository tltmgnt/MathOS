"""Failure-directed bounded retries for the frozen Ω-100 developer evaluation.

Reported search events are historical observations, not proof evidence.
Retry policies change resource limits only, not the mathematical targets.
"""
import argparse
import json
from collections import Counter
from pathlib import Path

from remetheon.memory.theorem_memory import _digest
from mathos.research import autonomous_theory as a
from mathos.research import bounded_dynamics_evaluation as e
from mathos.research import unified_dynamics as u
from mathos.research import portable_dynamics as portable
from mathos.research.integrated_dynamics_audit import oracle


def _require(ok,message):
    if not ok:
        raise ValueError(message)


def _jobs(row,case,p):
    jobs={}
    _require(type(row["jobs"]) is list and bool(row["jobs"]),"missing job roster")
    for entry in row["jobs"]:
        _require(type(entry) is dict and set(entry)=={"id","job","root"}
                 and type(entry["root"]) is bool,"invalid job entry")
        j=entry["job"]
        u._read(j)
        jid=_digest(j)
        _require(entry["id"]==jid and jid not in jobs,"invalid job identity")
        jobs[jid]=entry
    root_ids={jid for jid,x in jobs.items() if x["root"]}
    expected=case["seeded"] if row["arm"]=="static_seeded" else case["roots"]
    _require(root_ids=={_digest(j) for j in expected},"root roster mismatch")
    if row["arm"]!="autonomous":
        _require(root_ids==set(jobs),"unexpected static derived jobs")
    else:
        _require(len(jobs)<=p["max_jobs"],"job capacity exceeded")
    return jobs


def _check_row(row,case,p):
    """Recheck positive candidate claims and reconstruct dependency eligibility.

    Cannot establish that an omitted candidate was never found, or that
    reported work counters correspond to an actual run.
    """
    jobs=_jobs(row,case,p)
    verified={}
    outcomes=[]
    issues=[]
    for record in row["certificates"]:
        jid=record["job"]
        _require(jid in jobs,"unknown candidate job")
        j=jobs[jid]["job"]
        wrapped=record["certificate"]
        rid=_digest(wrapped)
        key=(jid,rid)
        _require(record["candidate"]==rid and key not in verified
                 and record["kind"]==j["kind"],"invalid candidate identity")
        checked=portable.export_packet(None,j,wrapped,work_cap=p["replay_cap_per_candidate"])
        status=checked["status"]
        label=None
        if status=="exported":
            label=e._label(case,j,wrapped)
            reproduced=portable.reproduce(checked["packet"],
                work_cap=p["replay_cap_per_candidate"],check_cap=0)
            status=reproduced["status"]
            if status=="exact_reproduced":
                try:
                    oracle(j,wrapped)
                except ValueError:
                    status="oracle_disagreement"
        verified[key]=(wrapped,status,label)
        outcomes.append({"job":jid,"candidate":rid,"status":status,"label":label})
        if status!=record["status"] or label!=record["label"]:
            issues.append("candidate_recheck_disagreement")
        if status!="exact_reproduced":
            issues.append("candidate_not_reproduced")
    # Rebuild eligibility from verified certificates, not a recorded edge flag.
    eligible={jid for jid,x in jobs.items() if x["root"]}
    pending=[]
    policy=a.problem(case["roots"],rates=p["rates"],powers=p["powers"],
                     max_jobs=p["max_jobs"],evidence="exact")
    seen_edges=set()
    for entry in row["edges"]:
        _require(row["arm"]=="autonomous","unexpected static dependencies")
        edge=entry["edge"]
        parent,child,rid,rule=(edge[k] for k in ("parent","child","candidate","rule"))
        key=(parent,rid,child,rule)
        _require(key not in seen_edges and parent in jobs and child in jobs,
                 "invalid dependency identity")
        seen_edges.add(key)
        j=jobs[parent]["job"]
        target=jobs[child]["job"]
        premise=verified.get((parent,rid))
        valid=(premise is not None and premise[1]=="exact_reproduced"
               and a._RULES.get(j["kind"])==rule
               and a._TARGETS.get(j["kind"])==target["kind"]
               and a._RANK[j["kind"]]<a._RANK[target["kind"]]
               and edge.get("historical_evidence")=="exact")
        if valid:
            valid=any(_digest(x)==child for x in a._derive(policy,j,premise[0]))
        if valid and entry["status"]=="premise_checked":
            pending.append((parent,child))
        else:
            issues.append("dependency_unconfirmed")
    # Strict ranks already constrain depth; fixed point handles roster ordering.
    for _ in range(len(jobs)):
        more={child for parent,child in pending if parent in eligible}-eligible
        if not more:
            break
        eligible.update(more)
    if eligible!=set(jobs):
        issues.append("unverified_job_origin")
    hits={label for (jid,_),(_,status,label) in verified.items()
          if jid in eligible and status=="exact_reproduced" and label is not None}
    wanted=set(case["targets"])
    negative=set(case["negative_controls"])
    computed={"hits":sorted(hits),"target_hits":sorted(hits&wanted),
              "unresolved_targets":sorted(wanted-hits),"negative_control_hits":sorted(hits&negative)}
    for key,value in computed.items():
        if row[key]!=value:
            issues.append("reported_"+key+"_disagreement")
    if computed["negative_control_hits"]:
        issues.append("negative_control_hit")
    return {**computed,"issues":sorted(set(issues)),"candidate_rechecks":outcomes}


def _validate_report(report):
    _require(type(report) is dict and set(report)=={"payload","digest","python"},
             "invalid evaluation report")
    payload=report["payload"]
    _require(type(payload) is dict and set(payload)=={"version","protocol","protocol_digest",
                                                    "scope","rows","summary"},"invalid evaluation payload")
    p=e.protocol()
    _require(payload["version"]=="bounded-dynamics-results/v1"
             and payload["scope"]=="public_developer_fixtures_exact_not_kernel"
             and payload["protocol"]==p and payload["protocol_digest"]==_digest(p)
             and report["digest"]==_digest(payload),"protocol or report digest mismatch")
    _require(type(payload["rows"]) is list,"invalid evaluation rows")
    cases={c["name"]:c for c in p["cases"]}
    expected={(name,arm) for name in cases for arm in p["arms"]}
    seen=set()
    for row in payload["rows"]:
        key=(row["case"],row["arm"])
        _require(key in expected and key not in seen,"missing, duplicate or unknown arm")
        seen.add(key)
        _require(type(row["dispatches"]) is int and row["dispatches"]==p["dispatches_per_arm"]
                 and row["checker_calls"]==0,"dispatch/checker contract mismatch")
        for k in ("charged_search_work","charged_verification_work","denied_work_charges"):
            _require(type(row[k]) is int and row[k]>=0,"invalid resource count")
        _require(row["charged_search_work"]<=row["dispatches"]*p["work_cap_per_dispatch"],
                 "reported work exceeds cap")
        _require(type(row["events"]) is dict
                 and all(type(v) is int and v>=0 for v in row["events"].values())
                 and sum(row["events"].values())==row["dispatches"],"event count mismatch")
        _require(row["candidate_statuses"]==dict(Counter(x["status"] for x in row["certificates"])),
                 "candidate status count mismatch")
    _require(seen==expected and payload["summary"]==e.summarize(p,payload["rows"]),
             "incomplete evaluation or summary mismatch")
    return p,cases,payload["rows"]


def _policy(row,checked,p):
    """Fixed priority policy. At most one retry per autonomous case."""
    if checked["issues"]:
        return {"classification":"integrity_review_required","retry":None}
    events=row["events"]
    if any(events.get(k,0) for k in ("native:rejected","theory:rejected","theory:dependency_blocked")):
        return {"classification":"engine_or_dependency_review_required","retry":None}
    if not checked["unresolved_targets"]:
        return {"classification":"no_unresolved_declared_target","retry":None}
    if row["arm"]!="autonomous":
        return {"classification":"static_reference_unresolved","retry":None}
    # Aggregate events are clues, not a causal attribution to a target.
    if row["denied_work_charges"]:
        key="work_cap_per_dispatch"
        classification="resource_denial_observed"
    elif events.get("theory:capacity_reached",0):
        key="max_jobs"
        classification="capacity_event_observed"
    else:
        key="dispatches_per_arm"
        classification="bounded_search_unresolved"
    return {"classification":classification,
            "retry":{"parameter":key,"from":p[key],"to":2*p[key]}}


def diagnose(report):
    p,cases,rows=_validate_report(report)
    results=[]
    for row in rows:
        checked=_check_row(row,cases[row["case"]],p)
        results.append({"case":row["case"],"arm":row["arm"],"rechecked":checked,
                        **_policy(row,checked,p)})
    payload={"version":"dynamics-failure-diagnosis/v1","source_digest":report["digest"],
             "scope":"developer_recheck_historical_search_counts_unattested","rows":results}
    return {**payload,"digest":_digest(payload)}


def adapt(report):
    """Run bounded fresh retries; no proof credit without fresh rechecks."""
    p,cases,rows=_validate_report(report)
    diagnosis=diagnose(report)
    by_key={(row["case"],row["arm"]):row for row in rows}
    retries=[]
    for entry in diagnosis["rows"]:
        change=entry["retry"]
        if change is None:
            continue
        case=cases[entry["case"]]
        updated={**p,change["parameter"]:change["to"]}
        after=e._run_arm(case,"autonomous",updated)
        checked=_check_row(after,case,updated)
        before=entry["rechecked"]
        gained=sorted(set(checked["target_hits"])-set(before["target_hits"]))
        lost=sorted(set(before["target_hits"])-set(checked["target_hits"]))
        status=("integrity_review_required" if checked["issues"] else
                "verified_target_gain" if gained and not lost else
                "mixed_or_regressed" if lost else "no_verified_gain")
        original=by_key[(entry["case"],"autonomous")]
        retries.append({"case":entry["case"],"change":change,"status":status,
                        "gained":gained if not checked["issues"] else [],
                        "lost":lost,"before":before,"after":checked,"retry_row":after,
                        "original_search_work":original["charged_search_work"],
                        "retry_search_work":after["charged_search_work"]})
    payload={"version":"dynamics-adaptation-results/v1","source_digest":report["digest"],
             "diagnosis":diagnosis,"retries":retries,
             "scope":"fresh_budget_changed_developer_trials_not_causal_superiority"}
    return {**payload,"digest":_digest(payload)}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evaluation",required=True,type=Path)
    parser.add_argument("--output",required=True,type=Path)
    parser.add_argument("--retry",action="store_true")
    args=parser.parse_args()
    report=json.loads(args.evaluation.read_text(encoding="utf-8"))
    result=adapt(report) if args.retry else diagnose(report)
    args.output.write_text(json.dumps(result,sort_keys=True,indent=2)+"\n",encoding="utf-8")
    print(result["digest"])


if __name__=="__main__":
    main()
