"""Fixed, developer-authored mathematical regression cases.

These fixtures are deliberately visible and are NOT independent held-out
benchmark cases. Expected values are elementary mathematical calculations
or existing documented scoped examples, never obtained from the engine
being checked. Cases check the native router and the versioned evidence
contract; no kernel or Millennium claim is made.
"""
from itertools import combinations
from mathos.research import domain_router as router
from mathos.research.evidence_contracts import claim, evidence, replay, recheck_result
from remetheon.memory.theorem_memory import _json


def cases():
    sphere = [list(t) for t in combinations(range(5),4)]
    circuit = {"n":2,"gates":[{"op":"and","args":[1,2]}],"output":3}
    curve = {"a":0,"b":-2}
    modes = [[1,0,0],[-1,0,0]]
    rows = [{"k":k,"u":[[0,0],[1,0],[0,0]]} for k in modes]
    fixed = [
        ("P01","circuit.sat_compare",{"left":circuit,"right":circuit},"equivalent"),
        ("P02","circuit.anf_compare",{"left":circuit,"right":circuit},"equivalent"),
        ("P03","circuit.bounds",{"circuit":circuit},
         {"degree":2,"essential_inputs":2,"depth_lower_bound":1,"binary_gate_lower_bound":1}),
        ("R01","zeta.enclosure",{"sigma":2,"t":0,"terms":8,"bits":32,"method":"dirichlet"},"nonzero_enclosed"),
        ("R02","prime.count",{"n":100},25),
        ("R03","prime.count",{"n":10},4),
        ("N01","fluid.chain_tail_audit",{"initial":[],"viscosity":1,"order":2,"steps":[],"radius":"1/100"},"global_mild_solution"),
        ("N02","fluid.continuation_audit",{"initial":[],"viscosity":1,"order":2,"radius":"1/100","data_scope":"supplied_initial"},"global_mild_solution"),
        ("N03","fluid.instantaneous",{"modes":modes,"rows":rows,"viscosity":"1/3","orders":[0,1]},"instantaneous_full_rhs_retained"),
        ("B01","elliptic.scalar",{"curve":curve,"n":0,"point":[3,5]},None),
        ("B02","elliptic.local",{"curve":curve,"prime":5},0),
        ("B03","elliptic.coefficient",{"curve":curve,"factors":[[5,2]]},-5),
        ("B04","elliptic.nontorsion",{"curve":curve,"point":[3,5],"primes":[5,7,11]},"nontorsion"),
        ("H01","ideal.membership",{"variables":1,"generators":[[[[2],1]]],"target":[[[3],1]]},"member"),
        ("H02","ideal.membership",{"variables":1,"generators":[[[[2],1]]],"target":[[[1],1]]},"not_member"),
        ("H03","cohomology.simplicial",{"facets":[[0,1],[1,2],[0,2]]},[1,1]),
        ("H04","cohomology.simplicial",{"facets":[[0,1,2]]},[1,0,0]),
        ("H05","hodge.cycles",{"dimensions":[1],"codimension":1,"terms":[[[1],2]]},[[[1],["2","1"]]]),
        ("Y01","gauge.action",{"colors":2,"shape":[2,2],"links":[]},["0","1"]),
        ("Y02","gauge.covariance",{"colors":2,"shape":[2,2],"links":[],"gauges":[]},["0","1"]),
        ("Y03","gauge.finite_gap",{"colors":2,"shape":[4],"links":[],"delta":2},"lower_bound"),
        ("T01","topology.manifold",{"facets":sphere},[5,10,10,5]),
        ("T02","topology.sphere",{"facets":sphere},"sphere_via_known_poincare"),
        ("T03","topology.move",{"facets":sphere,"moves":[],"target":sphere},sphere),
    ]
    return [{"id":i,"obligation":router.request(op,args),"expected":expected}
            for i,op,args,expected in fixed]


def run_cases(*,source_sha):
    """Generate deterministic per-case outcomes, retaining mismatches."""
    for case in cases():
        body=case["obligation"]
        c=claim("domain",body,source_sha=source_sha)
        event={"id":case["id"],"operation":body["operation"],"domain":body["domain"],
               "claim":c["id"],"expected":case["expected"]}
        try:
            candidate=router.compute(body)
            item=evidence(c,candidate)
            first=replay(c,item,work_cap=1000,check_cap=1)["result"]
            fresh=recheck_result(c,item,first,work_cap=1000,check_cap=1)
            matched=(first["status"]=="resolved" and fresh["fresh_positive"]
                     and fresh["matches_previous"]
                     and _json(first["observation"])==_json(case["expected"]))
            event.update(outcome="matched" if matched else "unmatched",
                         result=first,repeat_matches=fresh["matches_previous"])
        except (ValueError,TypeError,KeyError,ArithmeticError) as exc:
            event.update(outcome="error",diagnostic=type(exc).__name__+": "+str(exc))
        yield event


def report(*,source_sha):
    rows=list(run_cases(source_sha=source_sha))
    catalog=router.catalog()
    covered={r["operation"] for r in rows}
    return {"version":"mathos-deterministic-regression/v1",
            "declared_source_sha":source_sha,"scope":"visible_developer_regression",
            "independent_held_out":False,"kernel_verified":False,
            "cases":rows,"matched":sum(r["outcome"]=="matched" for r in rows),
            "total":len(rows),"domains":sorted({r["domain"] for r in rows}),
            "operations_covered":sorted(covered),"operations_missing":sorted(set(catalog)-covered)}


def main(argv=None):
    import argparse
    import json
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source-sha",required=True)
    args=p.parse_args(argv)
    result=report(source_sha=args.source_sha)
    print(json.dumps(result,sort_keys=True,indent=2))
    return int(result["matched"]!=result["total"] or bool(result["operations_missing"]))


if __name__=="__main__":
    raise SystemExit(main())
