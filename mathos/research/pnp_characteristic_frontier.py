"""Audit characteristic-dependent toroidal degree separations."""
import argparse
import json
from pathlib import Path
from .pnp_characteristic import certify,verify,FIELDS
from .pnp_growing_width import family,balanced_cut
from .pnp_growing_width_frontier import balanced_strip
from .pnp_inference_complexity import budget
from remetheon.research.pnp_structural_kernel import Exhausted
from remetheon.research.pnp_outcome_engine import checkpoint

SCHEMA="mathos-pnp-characteristic-frontier/1"
SIDES=(5,6,8,12,16)


def summary(rows):
    odd=[x for x in rows if x["odd"]]
    return {"cases":len(rows),"odd_separations":len(odd),
            "sat_controls":len(rows)-len(odd),
            "fields":sorted({x["field"] for x in rows}),
            "max_variables":max((x["variables"] for x in rows),default=0),
            "max_odd_field_degree_lower":max((x["certificate"]["odd_field_refutation_degree_lower"] for x in odd),default=0),
            "max_binary_degree_upper":max((x["certificate"]["binary_refutation_degree_upper"] for x in odd),default=0),
            "local_coefficient_pairs":sum(x["certificate"]["local_coefficient_pairs"] for x in rows),
            "universal_obligations_closed":0}


def row(s,field,odd):
    n,f,_=family(s,odd=odd)
    p=certify(s,n,f,budget(),field=field,odd=odd)
    strip=balanced_strip(s)
    cut=balanced_cut(s,strip,budget())
    return {"side":s,"field":field,"odd":odd,"variables":n,"clauses":len(f),
            "certificate":p,"strip":strip,"cut":cut}


def run(*,checkpoint_path=None):
    r={"schema":SCHEMA,"rows":[],"completion":"running",
       "scope":"torus signed-cut obstruction; Boolean quotient degree after reduction",
       "formal_status":"documented family proof; structural and local coefficient premises replayed",
       "universal_obligation":"unresolved","p_equals_np_established":False,
       "p_not_equals_np_established":False,"novel_theorem_verified":False}
    try:
        for s in SIDES:
            for field in FIELDS:
                for odd in (True,False):
                    r["rows"].append(row(s,field,odd))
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
            or r["scope"]!="torus signed-cut obstruction; Boolean quotient degree after reduction"
            or r["formal_status"]!="documented family proof; structural and local coefficient premises replayed"
            or r["universal_obligation"]!="unresolved"
            or any(r[k] is not False for k in ("p_equals_np_established","p_not_equals_np_established","novel_theorem_verified"))):
        raise ValueError("invalid report governance")
    if [(x["side"],x["field"],x["odd"]) for x in r["rows"]]!=[(s,p,o) for s in SIDES for p in FIELDS for o in (True,False)]:
        raise ValueError("incomplete suite")
    for x in r["rows"]:
        s,p,o=x["side"],x["field"],x["odd"]
        n,f,_=family(s,odd=o)
        c=x["certificate"]
        verify(s,n,f,c,budget())
        strip=balanced_strip(s)
        if ((x["variables"],x["clauses"])!=(n,len(f)) or c["field"]!=p or c["degree"]!=s-1
                or c["torus"]["odd"] is not o or x["strip"]!=strip
                or x["cut"]!=balanced_cut(s,strip,budget()) or x["cut"]["size"]!=2*s):
            raise ValueError("case mismatch")
    if r["summary"]!=summary(r["rows"]):
        raise ValueError("incorrect aggregate")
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
