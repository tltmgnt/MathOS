"""Standalone evidence for field-specific degree-to-size transfer."""
import argparse
import json
from pathlib import Path
from .pnp_field_portfolio import graph_case,verify_graph,cycle_case,verify_cycle
from remetheon.research.pnp_structural_kernel import Exhausted
from remetheon.research.pnp_outcome_engine import checkpoint

SCHEMA="mathos-pnp-field-frontier/1"
GRAPH_CASES=tuple((k,s,o) for k,sizes in (("torus",(5,8,16)),("expander",(6,8,9,10)))
                  for s in sizes for o in (True,False))
CYCLE_SIZES=(4,5,6,10,12,31,33,64,96)


def summary(rows):
    odd=[r for r in rows if r["kind"]=="expander" and r["odd"]]
    return {"cases":len(rows),"binary_refutations":sum(r["selected_field"]==2 for r in rows),
            "ternary_refutations":sum(r["selected_field"]==3 for r in rows),
            "sat_witnesses":sum(r["decision"]=="sat" for r in rows),
            "max_variables":max((r["variables"] for r in rows),default=0),
            "positive_expander_exponent_parameters":sum(r["bound"]["ips_exponent_parameter"][0]>0 for r in odd),
            "expander_degree_bounds":[{"side":r["size"],"variables":r["variables"],
                "binary_degree":r["proof_stats"]["degree"],
                "odd_field_lower":r["bound"]["odd_field_degree_lower"],
                "exponent_parameter":r["bound"]["ips_exponent_parameter"]} for r in odd],
            "max_binary_monomial_occurrences":max((r["proof_stats"]["monomial_occurrences"]
                for r in rows if r["selected_field"]==2),default=0),
            "universal_obligations_closed":0}


def run(*,checkpoint_path=None):
    r={"schema":SCHEMA,"rows":[],"completion":"running",
       "scope":"ordinary polynomial calculus size; family-specific adaptive field selection",
       "formal_status":"documented signed-cut proof; imported size-degree and spectral theorems",
       "universal_obligation":"unresolved","p_equals_np_established":False,
       "p_not_equals_np_established":False,"novel_theorem_verified":False}
    try:
        for k,s,o in GRAPH_CASES:
            x=graph_case(k,s,o)
            verify_graph(x)
            r["rows"].append(x)
            if checkpoint_path:
                checkpoint(checkpoint_path,r)
        for m in CYCLE_SIZES:
            x=cycle_case(m)
            verify_cycle(x)
            r["rows"].append(x)
            if checkpoint_path:
                checkpoint(checkpoint_path,r)
        r["completion"]="completed"
    except (ValueError,AssertionError,Exhausted) as e:
        r["completion"]="diagnostic_required"
        r["reason"]=str(e)
    r["summary"]=summary(r["rows"])
    if checkpoint_path:
        checkpoint(checkpoint_path,r)
    return r


def audit(r):
    if (r["schema"]!=SCHEMA or r["completion"]!="completed"
            or r["scope"]!="ordinary polynomial calculus size; family-specific adaptive field selection"
            or r["formal_status"]!="documented signed-cut proof; imported size-degree and spectral theorems"
            or r["universal_obligation"]!="unresolved"
            or any(r[k] is not False for k in ("p_equals_np_established","p_not_equals_np_established","novel_theorem_verified"))):
        raise ValueError("invalid governance")
    count=len(GRAPH_CASES)
    if len(r["rows"])!=count+len(CYCLE_SIZES):
        raise ValueError("incomplete suite")
    if [(x["kind"],x["size"],x["odd"]) for x in r["rows"][:count]]!=list(GRAPH_CASES):
        raise ValueError("incorrect graph suite")
    if [x["size"] for x in r["rows"][count:]]!=list(CYCLE_SIZES):
        raise ValueError("incorrect cycle suite")
    for x in r["rows"][:count]:
        verify_graph(x)
    for x in r["rows"][count:]:
        verify_cycle(x)
    if r["summary"]!=summary(r["rows"]):
        raise ValueError("aggregate mismatch")
    return True


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--checkpoint",type=Path)
    p.add_argument("--audit",type=Path)
    a=p.parse_args(argv)
    try:
        if a.audit:
            if a.audit.stat().st_size>32_000_000:
                raise ValueError("oversized report")
            audit(json.loads(a.audit.read_text(encoding="utf-8")))
            print(json.dumps({"status":"replayed","universal_obligation":"unresolved"}))
            return 0
        r=run(checkpoint_path=a.checkpoint)
        print(json.dumps(r,indent=2,sort_keys=True))
        return int(r["completion"]!="completed")
    except (OSError,ValueError,TypeError,KeyError,Exhausted) as e:
        p.error(str(e))


if __name__=="__main__":
    raise SystemExit(main())
