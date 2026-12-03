"""Audited fixed-field obstructions and mixed-field branching controls."""
import argparse
import json
from pathlib import Path
from .pnp_multicharacteristic import certify,verify,SIZES
from remetheon.research.pnp_outcome_engine import checkpoint
from remetheon.research.pnp_structural_kernel import Exhausted

SCHEMA="mathos-pnp-multicharacteristic-frontier/1"
CASES=tuple((k,s,a,b) for k,sizes in SIZES.items() for s in sizes
            for a,b in ((True,True),(True,False),(False,True),(False,False)))


def summary(rows):
    unsat=[r for r in rows if r["decision"]=="unsat"]
    return {"cases":len(rows),"mixed_field_refutations":len(unsat),
            "sat_witnesses":len(rows)-len(unsat),
            "binary_branch_refutations":sum(r["binary_odd"] for r in rows),
            "ternary_branch_refutations":sum(r["ternary_odd"] for r in rows),
            "forbidden_orbit_factors":sum(r["ternary_checks"]["forbidden_orbit_factors"] for r in rows),
            "positive_size_parameters":sum(r["bound"]["ips_exponent_parameter"][0]>0 for r in unsat),
            "max_variables":max((r["variables"] for r in rows),default=0),
            "fixed_field_bounds":[{"kind":r["kind"],"side":r["side"],"variables":r["variables"],
                "initial_width":r["bound"]["initial_width"],
                "degree_lower":r["bound"]["fixed_field_degree_lower"],
                "exponent_parameter":r["bound"]["ips_exponent_parameter"]} for r in unsat],
            "universal_obligations_closed":0}


def run(*,checkpoint_path=None):
    r={"schema":SCHEMA,"rows":[],"completion":"running",
       "scope":"ordinary fixed-field PC versus checked heterogeneous branching",
       "formal_status":"documented character kernel and restriction proof; finite premises checked",
       "universal_obligation":"unresolved","p_equals_np_established":False,
       "p_not_equals_np_established":False,"novel_theorem_verified":False}
    try:
        for k,s,a,b in CASES:
            r["rows"].append(certify(k,s,a,b))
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
            or r["scope"]!="ordinary fixed-field PC versus checked heterogeneous branching"
            or r["formal_status"]!="documented character kernel and restriction proof; finite premises checked"
            or r["universal_obligation"]!="unresolved"
            or any(r[k] is not False for k in ("p_equals_np_established","p_not_equals_np_established","novel_theorem_verified"))):
        raise ValueError("invalid governance")
    if [(x["kind"],x["side"],x["binary_odd"],x["ternary_odd"]) for x in r["rows"]]!=list(CASES):
        raise ValueError("incomplete suite")
    for row in r["rows"]:
        verify(row)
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
