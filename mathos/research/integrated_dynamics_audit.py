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
from fractions import Fraction as Q
from pathlib import Path

from mathos.memory.theorem_memory import TheoremMemory, _digest
from mathos.research import autonomous_theory as a
from mathos.research import continuous_invariants as c
from mathos.research import lyapunov_synthesis as l
from mathos.research import observable_closure as o
from mathos.research import polynomial_conservation as d
from mathos.research import unified_dynamics as u


def _need(condition, message):
    if not condition:
        raise ValueError(message)


def _decode(raw):
    return {tuple(m):Q(int(n,16),int(k,16)) for m,n,k in raw}


def _encode(p):
    return [[list(m),format(v.numerator,"x"),format(v.denominator,"x")]
            for m,v in sorted(p.items()) if v]


def _poly(*terms):
    return _encode({tuple(m):Q(v) for m,v in terms})


def _sum(parts):
    out={}
    for p in parts:
        for m,v in p.items():
            out[m]=out.get(m,Q(0))+v
    return {m:v for m,v in out.items() if v}


def _scale(p,k):
    return {m:v*k for m,v in p.items() if v*k}


def _mul(p,q):
    return _sum({tuple(x+y for x,y in zip(m,n)):v*w}
                for m,v in p.items() for n,w in q.items())


def _power(p,k,n):
    result={(0,)*n:Q(1)}
    for _ in range(k):
        result=_mul(result,p)
    return result


def _compose(p,components,n):
    terms=[]
    for m,v in p.items():
        term={(0,)*n:v}
        for k,f in zip(m,components):
            term=_mul(term,_power(f,k,n))
        terms.append(term)
    return _sum(terms)


def _lie(p,f):
    terms=[]
    for m,v in p.items():
        for i,k in enumerate(m):
            if k:
                reduced=m[:i]+(k-1,)+m[i+1:]
                terms.append(_mul({reduced:v*k},f[i]))
    return _sum(terms)


def _components(system):
    return [_decode(raw) for raw in system["components"]]


def _sos(raw):
    parts=[]
    for term in raw:
        w=Q(term["weight"])
        _need(w>0,"oracle nonpositive square weight")
        p=_decode(term["polynomial"])
        parts.append(_scale(_mul(p,p),w))
    return _sum(parts)


def _lyapunov(field,item):
    n=field["dimension"]
    f=_components(field)
    v=_decode(item["polynomial"])
    norm={tuple(2*int(i==j) for i in range(n)):Q(1) for j in range(n)}
    _need(all((0,)*n not in p for p in f),"oracle non-equilibrium")
    _need((0,)*n not in v and v==_sum([norm,_sos(item["positivity"])]),
          "oracle positivity")
    _need(_scale(_lie(v,f),-1)==_sos(item["decay"]),"oracle decay")
    return v,f


def oracle(job,envelope):
    """Exact identity cross-check on the bounded fixture outputs only.

    Native verification separately checks schemas, digest bindings and
    closure independence. This oracle checks polynomial identities.
    """
    kind,p,item=job["kind"],job["inputs"],envelope["native"]
    if kind=="discrete_invariant":
        q=_decode(item["polynomial"])
        _need(q==_compose(q,_components(p),p["dimension"]),"oracle discrete invariant")
    elif kind=="continuous_invariant":
        _need(not _lie(_decode(item["polynomial"]),_components(p)),"oracle continuous invariant")
    elif kind=="discrete_bridge":
        f,g=_components(p["target"]),_components(p["source"])
        h=_components(item["bridge"])
        n=p["target"]["dimension"]
        _need([_compose(q,f,n) for q in h]==[_compose(q,h,n) for q in g],"oracle bridge")
    elif kind=="discrete_closure":
        n=p["system"]["dimension"]
        h=[_decode(x) for x in item["basis"]]
        f=_components(p["system"])
        g=_components(item["linear_system"])
        _need(len(h)==len(g),"oracle closure dimension")
        _need([_compose(q,f,n) for q in h]==[_compose(q,h,n) for q in g],"oracle closure")
        _need(len(p["seeds"])==len(item["seed_rows"]),"oracle seed count")
        for seed,row in zip(p["seeds"],item["seed_rows"]):
            reconstruction=_sum(_scale(h[i],v) for (i,),v in _decode(row).items())
            _need(reconstruction==_decode(seed),"oracle seed reconstruction")
    elif kind=="differential_relation":
        q=_decode(p["observable"])
        f=_components(p["field"])
        op=_decode(item["operator"])
        terms=[]
        for k in range(max(op)[0]+1):
            if (k,) in op:
                terms.append(_scale(q,op[(k,)]))
            if k<max(op)[0]:
                q=_lie(q,f)
        _need(not _sum(terms),"oracle differential relation")
    elif kind=="lyapunov":
        _lyapunov(p["field"],item)
    elif kind=="strict_stability":
        v,f=_lyapunov(p["field"],item["lyapunov"])
        k,beta=item["power"],Q(item["rate"])
        _need(beta>0 and k>=1,"oracle strict parameters")
        expected=_sum([_scale(_power(v,k,p["field"]["dimension"]),beta),
                       _sos(item["residual"])])
        _need(_scale(_lie(v,f),-1)==expected,"oracle strict decay")
    else:
        raise ValueError("unsupported oracle kind")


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
