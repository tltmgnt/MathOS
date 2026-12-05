"""Deterministic developer regression for the Ω-089–096 dynamics stack.

A separate sparse-polynomial oracle checks identities without invoking
the discovery or native verification arithmetic. This is not independent
external reproduction, a formal refinement proof, or a benchmark claim.
"""
import argparse
import copy
import hashlib
import json
import platform
import tempfile
from collections import Counter
from pathlib import Path

from remetheon.memory.theorem_memory import TheoremMemory, _digest
from mathos.research import autonomous_theory as a
from mathos.research import continuous_invariants as c
from mathos.research import lyapunov_synthesis as l
from mathos.research import observable_closure as o
from mathos.research import polynomial_conservation as d
from mathos.research import unified_dynamics as u
from mathos.research.dynamics_polynomial_oracle import _need, _poly, oracle


def fixtures():
    x=_poly(((1,0),1))
    y=_poly(((0,1),1))
    shear=d.polynomial_map(2,[x,_poly(((0,1),1),((2,0),1))])
    linear=d.polynomial_map(2,[_poly(((1,0),1),((0,1),1)),y])
    oscillator=c.vector_field(2,[y,_poly(((1,0),-1))])
    nonlinear=c.vector_field(2,[_poly(((1,0),-1),((0,2),-1)),
                                  _poly(((1,1),1),((0,1),-1))])
    return [
        ("nonlinear_energy",a.problem([u.job("lyapunov",l.problem(nonlinear,max_weight=1))],
                                      rates=["3","2","1"],powers=[1],max_jobs=8),100),
        ("discrete_and_continuous",a.problem([
            u.job("discrete_bridge",{"target":shear,"source":linear}),
            u.job("discrete_closure",o.problem(shear,[y])),
            u.job("continuous_invariant",oscillator),
        ],max_jobs=24,powers=[1]),300),
    ]


def _run(p,steps,path,restart):
    m=TheoremMemory(path)
    a1=a.AutonomousTheory(m,p)
    counts=Counter()
    charged=0
    denied=0
    try:
        for i in range(steps):
            if restart and i==steps//2:
                before=a1.snapshot()
                m.close()
                m=TheoremMemory(path)
                a1=a.AutonomousTheory(m,p)
                _need(a1.snapshot()==before,"restart snapshot mismatch")
            event=a1.step(work_cap=100000,check_cap=0)
            usage=event["usage"]
            charged+=usage["charged_work_units"]
            denied+=usage["denied_work_charges"]
            _need(usage["checker_calls"]==0 and usage["charged_work_units"]<=100000,"allowance mismatch")
            result=event["result"]
            # Discover lanes return a unified agenda event; promotion lanes
            # return a native theory result. Keep those event scopes distinct.
            if result.get("version")=="unified-dynamics-event/v1":
                status=result["result"]["status"]
                counts["native:"+status]+=1
            else:
                status=result["status"]
                counts["theory:"+status]+=1
            _need(status not in ("rejected","dependency_blocked"),"unexpected event: "+str(event))
        jobs=list(a1.jobs())
        edges=list(a1.dependencies())
        checked=[]
        for row in jobs:
            j=row["job"]
            for item in a1.candidates(row["id"]):
                envelope=item["certificate"]
                _need(_digest(envelope)==item["id"],"candidate digest")
                result=u.verify(j,envelope,work_cap=100000)
                _need(result["status"]==u._KINDS[j["kind"]][3],"native replay failed")
                oracle(j,envelope)
                wrong=copy.deepcopy(envelope)
                wrong["job"]="invalid"
                _need(u.verify(j,wrong,work_cap=100000)["status"]=="rejected","binding tamper accepted")
                checked.append({"job":row["id"],"kind":j["kind"],"id":item["id"],
                                "certificate":envelope})
        for edge in edges:
            result=a1.replay_dependency(edge["parent"],edge["candidate"],edge["child"],
                                        edge["rule"],work_cap=100000)
            _need(result["status"]=="premise_checked","dependency replay failed")
            _need(a1.replay_dependency(edge["parent"],edge["candidate"],edge["child"],
                       "invalid_rule",work_cap=100000)["status"]=="rejected","forged rule accepted")
        return {"snapshot":a1.snapshot(),"events":dict(sorted(counts.items())),
                "charged_work":charged,"denied_work_charges":denied,
                "jobs":jobs,"edges":edges,"certificates":checked}
    finally:
        m.close()


def run():
    results={}
    all_kinds=set()
    all_rules=set()
    with tempfile.TemporaryDirectory() as folder:
        for name,p,steps in fixtures():
            first=_run(p,steps,Path(folder)/(name+"-direct.sqlite"),False)
            second=_run(p,steps,Path(folder)/(name+"-restart.sqlite"),True)
            _need(first==second,"restart diverged: "+name)
            kinds={x["kind"] for x in first["certificates"]}
            rules={x["rule"] for x in first["edges"]}
            all_kinds.update(kinds)
            all_rules.update(rules)
            if name=="nonlinear_energy":
                _need({"lyapunov","strict_stability","differential_relation"}<=kinds,
                      "missing energy chain")
                expected=_poly(((0,),2),((1,),1))
                _need(any(x["kind"]=="differential_relation" and
                          x["certificate"]["native"]["operator"]==expected
                          for x in first["certificates"]),"missing energy annihilator")
            results[name]={"restart_equal":True,"dispatches":steps,
                           "kinds":sorted(kinds),"rules":sorted(rules),**first}
    _need(all_kinds==set(u._KINDS),"missing native engine coverage")
    _need(all_rules==set(a._RULES.values()),"missing promotion rule coverage")
    payload={"version":"integrated-dynamics-regression/v1","scope":"developer_fixtures_exact_not_kernel",
             "scenarios":results,"kinds":sorted(all_kinds),"rules":sorted(all_rules)}
    raw=json.dumps(payload,sort_keys=True,separators=(",",":")).encode()
    return {"payload":payload,"sha256":hashlib.sha256(raw).hexdigest(),
            "python":platform.python_version()}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",required=True,type=Path)
    args=parser.parse_args()
    report=run()
    args.output.write_text(json.dumps(report,sort_keys=True,indent=2)+"\n",encoding="utf-8")
    print(report["sha256"])


if __name__=="__main__":
    main()
