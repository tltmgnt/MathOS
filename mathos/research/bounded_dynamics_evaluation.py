"""Bounded, matched developer evaluation of polynomial dynamics research.

The public fixture protocol is frozen in source; it is not held out.
No measured result is supplied until this module actually executes.
"""
import argparse
import json
import platform
from collections import Counter
from fractions import Fraction
from pathlib import Path

from remetheon.memory.theorem_memory import TheoremMemory, _digest
from mathos.research import autonomous_theory as a
from mathos.research import continuous_invariants as c
from mathos.research import differential_relations as r
from mathos.research import lyapunov_synthesis as l
from mathos.research import nonlinear_stability as s
from mathos.research import unified_dynamics as u
from mathos.research import portable_dynamics as portable
from mathos.research.integrated_dynamics_audit import oracle
from mathos.research.operator_algebra import _encode


ARMS=("static_roots","autonomous","static_seeded")
DISPATCHES=100
WORK_CAP=100000
REPLAY_CAP=100000
RATES=["3","2","1"]
POWERS=[1,2]
TARGETS=("lyapunov","strict_power_1","strict_power_2","energy_relation")


def poly(*terms):
    return _encode({tuple(m):Fraction(v) for m,v in terms})


def square(w,p):
    return {"weight":str(w),"polynomial":p}


def _case(name,field,v,base,expected,negative):
    roots=[u.job("lyapunov",l.problem(field,max_weight=1))]
    seeded=list(roots)
    if base is not None:
        seeded.extend(u.job("strict_stability",s.problem(field,base,RATES,power=k))
                      for k in POWERS)
        seeded.append(u.job("differential_relation",r.problem(field,v)))
    return {"name":name,"field":field,"observable":v,"roots":roots,
            "seeded":seeded,"targets":list(expected),"negative_controls":list(negative)}


def protocol():
    x=poly(((1,0),1))
    y=poly(((0,1),1))
    v=poly(((2,0),1),((0,2),1))
    f=c.vector_field(2,[poly(((1,0),-1),((0,2),-1)),
                        poly(((1,1),1),((0,1),-1))])
    base=l.certificate(f,v,[],[square(2,x),square(2,y)])
    nonlinear=_case("nonlinear_energy",f,v,base,
                    ("lyapunov","strict_power_1","energy_relation"),("strict_power_2",))
    x1=poly(((1,),1))
    v1=poly(((2,),1))
    f=c.vector_field(1,[poly(((3,),-1))])
    base=l.certificate(f,v1,[],[square(2,v1)])
    cubic=_case("cubic_dissipation",f,v1,base,
                ("lyapunov","strict_power_2"),("strict_power_1","energy_relation"))
    f=c.vector_field(2,[y,poly(((1,0),-1))])
    base=l.certificate(f,v,[],[])
    oscillator=_case("conservative_oscillator",f,v,base,
                     ("lyapunov","energy_relation"),("strict_power_1","strict_power_2"))
    # An invariant root lets autonomy reach the conserved-energy relation.
    # In all arms the root information is identical.
    oscillator["roots"].append(u.job("continuous_invariant",f))
    oscillator["seeded"].append(u.job("continuous_invariant",f))
    f=c.vector_field(1,[x1])
    unstable=_case("unstable_linear",f,v1,None,(),("lyapunov","strict_power_1","strict_power_2"))
    f=c.vector_field(1,[poly(((2,),1))])
    growing=u.job("differential_relation",r.problem(f,x1))
    growth={"name":"growing_derivatives","field":f,"observable":x1,
            "roots":[growing],"seeded":[growing],"targets":[],
            "negative_controls":["energy_relation"]}
    return {"version":"bounded-dynamics-evaluation/v1","arms":list(ARMS),
            "dispatches_per_arm":DISPATCHES,"work_cap_per_dispatch":WORK_CAP,
            "checker_cap":0,"replay_cap_per_candidate":REPLAY_CAP,
            "rates":list(RATES),"powers":list(POWERS),"max_jobs":16,
            "cases":[nonlinear,cubic,oscillator,unstable,growth]}


def _label(case,j,wrapped):
    kind=j["kind"]
    p=j["inputs"]
    native=wrapped["native"]
    v=case["observable"]
    if kind=="lyapunov" and p["field"]==case["field"] and native["polynomial"]==v:
        return "lyapunov"
    if (kind=="strict_stability" and p["field"]==case["field"]
            and native["lyapunov"]["polynomial"]==v):
        return "strict_power_"+str(native["power"])
    if (kind=="differential_relation" and p["field"]==case["field"]
            and p["observable"]==v):
        return "energy_relation"
    return None


def _status(event):
    result=event["result"]
    if result.get("version")=="unified-dynamics-event/v1":
        return "native:"+result["result"]["status"]
    return ("native:" if event.get("version")=="unified-dynamics-event/v1"
            else "theory:")+result["status"]


def _eligible_jobs(jobs,edge_reports):
    known={row["id"] for row in jobs}
    eligible={row["id"] for row in jobs if row["root"]}
    edges=[(row["edge"]["parent"],row["edge"]["child"]) for row in edge_reports
           if row["status"]=="premise_checked"]
    if any(parent not in known or child not in known for parent,child in edges):
        raise ValueError("dependency references unknown job")
    for _ in range(len(known)):
        more={child for parent,child in edges if parent in eligible}-eligible
        if not more:
            break
        eligible.update(more)
    return eligible


def _run_arm(case,arm,p):
    memory=TheoremMemory(":memory:")
    try:
        if arm=="autonomous":
            agenda=a.AutonomousTheory(memory,a.problem(case["roots"],rates=p["rates"],
                powers=p["powers"],max_jobs=p["max_jobs"],evidence="exact"))
        else:
            roster=case["roots"] if arm=="static_roots" else case["seeded"]
            agenda=u.UnifiedDynamics(memory,roster)
        events=Counter()
        work=checks=denials=0
        for _ in range(p["dispatches_per_arm"]):
            event=agenda.step(work_cap=p["work_cap_per_dispatch"],check_cap=0)
            events[_status(event)]+=1
            usage=event["usage"]
            work+=usage["charged_work_units"]
            checks+=usage["checker_calls"]
            denials+=usage["denied_work_charges"]
            if usage["charged_work_units"]>p["work_cap_per_dispatch"] or usage["checker_calls"]:
                raise ValueError("evaluation allowance violated")
        if arm=="autonomous":
            jobs=list(agenda.jobs())
            edges=list(agenda.dependencies())
        else:
            jobs=[{"id":jid,"job":j,"root":True} for jid,j in agenda.jobs.items()]
            edges=[]
        records=[]
        edge_reports=[]
        verified_hits=[]
        verification_work=0
        for row in jobs:
            j=row["job"]
            for item in agenda.candidates(row["id"]):
                wrapped=item["certificate"]
                if item["id"]!=_digest(wrapped):
                    raise ValueError("candidate identity changed")
                exported=portable.export_packet(None,j,wrapped,work_cap=p["replay_cap_per_candidate"])
                verification_work+=exported["usage"]["charged_work_units"]
                status=exported["status"]
                label=_label(case,j,wrapped) if status=="exported" else None
                if status=="exported":
                    reproduced=portable.reproduce(exported["packet"],
                        work_cap=p["replay_cap_per_candidate"],check_cap=0)
                    verification_work+=reproduced["usage"]["charged_work_units"]
                    status=reproduced["status"]
                    if status=="exact_reproduced":
                        try:
                            oracle(j,wrapped)
                        except ValueError:
                            status="oracle_disagreement"
                        else:
                            if label is not None:
                                verified_hits.append((row["id"],label))
                records.append({"job":row["id"],"candidate":item["id"],"kind":j["kind"],
                                "label":label,"status":status,"certificate":wrapped})
        for edge in edges:
            checked=agenda.replay_dependency(edge["parent"],edge["candidate"],edge["child"],
                edge["rule"],work_cap=p["replay_cap_per_candidate"],check_cap=0)
            verification_work+=checked["usage"]["charged_work_units"]
            edge_reports.append({"edge":edge,"status":checked["status"]})
        # Only a freshly replayed path from a declared root may confer
        # eligibility on derived discoveries. Historical edge flags alone
        # cannot credit downstream targets.
        eligible=_eligible_jobs(jobs,edge_reports)
        hits={label for jid,label in verified_hits if jid in eligible}
        wanted=set(case["targets"])
        negative=set(case["negative_controls"])
        return {"arm":arm,"dispatches":p["dispatches_per_arm"],"events":dict(sorted(events.items())),
                "charged_search_work":work,"checker_calls":checks,"denied_work_charges":denials,
                "charged_verification_work":verification_work,"jobs":jobs,"edges":edge_reports,
                "certificates":records,"hits":sorted(hits),"target_hits":sorted(hits&wanted),
                "unresolved_targets":sorted(wanted-hits),"negative_control_hits":sorted(hits&negative),
                "candidate_statuses":dict(sorted(Counter(x["status"] for x in records).items()))}
    finally:
        memory.close()


def summarize(p,rows):
    out={}
    for arm in p["arms"]:
        subset=[row for row in rows if row["arm"]==arm]
        out[arm]={"target_hits":sum(len(row["target_hits"]) for row in subset),
                  "unresolved_targets":sum(len(row["unresolved_targets"]) for row in subset),
                  "negative_control_hits":sum(len(row["negative_control_hits"]) for row in subset),
                  "search_work":sum(row["charged_search_work"] for row in subset),
                  "verification_work":sum(row["charged_verification_work"] for row in subset),
                  "dispatches":sum(row["dispatches"] for row in subset),
                  "candidate_statuses":dict(sorted(sum((Counter(row["candidate_statuses"])
                                                       for row in subset),Counter()).items()))}
    return out


def run():
    p=protocol()
    rows=[]
    for case in p["cases"]:
        for arm in p["arms"]:
            rows.append({"case":case["name"],**_run_arm(case,arm,p)})
    payload={"version":"bounded-dynamics-results/v1","protocol":p,"protocol_digest":_digest(p),
             "scope":"public_developer_fixtures_exact_not_kernel","rows":rows,
             "summary":summarize(p,rows)}
    return {"payload":payload,"digest":_digest(payload),"python":platform.python_version()}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",required=True,type=Path)
    args=parser.parse_args()
    report=run()
    args.output.write_text(json.dumps(report,sort_keys=True,indent=2)+"\n",encoding="utf-8")
    print(report["digest"])


if __name__=="__main__":
    main()
