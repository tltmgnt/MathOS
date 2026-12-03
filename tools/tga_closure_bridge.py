"""Independent proof-trace checker and finite closure refinement experiment.

A legal forward trace proves membership in every closed superset of the seeds.
Checking saturation of its final set proves the converse. No queue counters
or antichain solver are used to check the trace.
"""
from copy import deepcopy
from itertools import combinations

from remetheon.proof_analysis.gap_analysis import Claim
from tools import tga_dual_certificate as c


def require(ok, message):
    if not ok:
        raise ValueError(message)


def verify_trace(graph, enabled, trace):
    require(type(trace) is dict and set(trace) == {"initial", "steps", "known"},
            "trace schema")
    leaves = {k for k, v in graph.items() if v.state == "open"}
    require(set(enabled) <= leaves, "enabled non-open claim")
    initial = set(enabled) | {k for k,v in graph.items() if v.state == "established_external"}
    require(trace["initial"] == sorted(initial), "initial seed mismatch")
    require(type(trace["steps"]) is list and len(trace["steps"]) <= len(graph)-len(initial),
            "trace step bound")
    rules = [(k, set(route)) for k,v in sorted(graph.items()) for route in v.routes]
    known = set(initial)
    for step in trace["steps"]:
        require(type(step) is dict and set(step) == {"rule", "head"}, "step schema")
        rid = step["rule"]
        require(type(rid) is int and 0 <= rid < len(rules), "invalid rule index")
        head, premises = rules[rid]
        require(step["head"] == head and head not in known, "invalid new head")
        require(premises <= known, "ungrounded step")
        known.add(head)
    require(trace["known"] == sorted(known), "final set mismatch")
    require(all(not premises <= known or head in known for head, premises in rules),
            "unsaturated final set")
    return known


def synchronous(graph, enabled):
    known = set(enabled) | {k for k,v in graph.items() if v.state == "established_external"}
    rules = [(k, set(route)) for k,v in graph.items() for route in v.routes]
    for _ in range(len(graph)+1):
        new = known | {k for k,route in rules if route <= known}
        if new == known:
            return known
        known = new
    raise ValueError("oracle did not stabilize")


def selections(leaves):
    if len(leaves) <= 8:
        return [list(s) for n in range(len(leaves)+1) for s in combinations(leaves,n)]
    # Large fixtures deliberately use specified boundary assignments.
    rows = {(), tuple(leaves)}
    rows.update((x,) for x in leaves)
    rows.update(tuple(y for y in leaves if y != x) for x in leaves)
    return [list(s) for s in sorted(rows, key=lambda s:(len(s),s))]


def graph_of(row):
    return {k: Claim(v["label"],v["state"],tuple(tuple(r) for r in v["routes"]),v["note"])
            for k,v in row["graph"].items()}


def evaluate(name, graph, target):
    leaves = sorted(k for k,v in graph.items() if v.state == "open")
    model = c.Model(graph,target,c.Budget(c.Limits()))
    rows = []
    for enabled in selections(leaves):
        # Bound each decision/trace separately rather than accumulate a budget
        # across unrelated assignments. The outer CI wall timeout is separate.
        model.budget = c.Budget(c.Limits())
        decision = model.closes(enabled)
        trace = {}
        traced = model.closes(enabled, trace=trace)
        known = verify_trace(graph, enabled, trace)
        require(known == synchronous(graph, enabled), "closure oracle differs")
        require(decision == traced == (target in known), "queue decision differs")
        rows.append({"enabled": enabled,"decision": decision,
                     "known_count": len(known),"steps": len(trace["steps"]),
                     "trace_sha256": c.digest(trace)})
    return {"case": name,"graph_sha256": c.digest(model.graph_data),
            "assignments": rows,"assignment_count":len(rows),
            "exhaustive":len(leaves)<=8,"open_leaves":len(leaves)}


def negative_controls():
    graph = {"x":Claim("x","open"),"y":Claim("y","derived",(("x",),)),
             "z":Claim("z","derived",(("y",),))}
    model = c.Model(graph,"z",c.Budget(c.Limits()))
    trace = {}
    require(model.closes(["x"],trace=trace),"positive trace")
    verify_trace(graph,["x"],trace)
    mutations = []
    bad = deepcopy(trace); bad["steps"].reverse(); mutations.append(("reordered",bad,"ungrounded"))
    bad = deepcopy(trace); bad["steps"].pop(); bad["known"].remove("z"); mutations.append(("truncated",bad,"unsaturated"))
    bad = deepcopy(trace); bad["steps"][0]["rule"] = -1; mutations.append(("bad_rule",bad,"invalid rule"))
    bad = deepcopy(trace); bad["initial"] = ["x","y"]; mutations.append(("seed_injection",bad,"seed"))
    bad = deepcopy(trace); bad["known"].remove("z"); mutations.append(("final_omission",bad,"final set"))
    records = []
    for name,mutant,message in mutations:
        try:
            verify_trace(graph,["x"],mutant)
        except ValueError as exc:
            require(message in str(exc),"wrong mutation rejection")
            records.append({"mutation":name,"rejected":True,"sha256":c.digest(mutant)})
        else:
            raise ValueError("invalid trace accepted")
    cyclic = {"a":Claim("a","derived",(("b",),)), "b":Claim("b","derived",(("a",),))}
    forged = {"initial":[],"steps":[{"rule":0,"head":"a"},{"rule":1,"head":"b"}],"known":["a","b"]}
    try:
        verify_trace(cyclic,[],forged)
    except ValueError as exc:
        require("ungrounded" in str(exc),"wrong cycle rejection")
        records.append({"mutation":"circular_bootstrap","rejected":True,"sha256":c.digest(forged)})
    else:
        raise ValueError("cycle bootstrap accepted")
    return records


def run(baseline):
    rows = [evaluate(name,graph_of(row),row["certificate"]["target"])
            for name,row in sorted(baseline.items())]
    negatives = negative_controls()
    return {"cases":rows,"case_count":len(rows),
            "assignments_checked":sum(r["assignment_count"] for r in rows),
            "exhaustive_assignments":sum(r["assignment_count"] for r in rows if r["exhaustive"]),
            "sampled_assignments":sum(r["assignment_count"] for r in rows if not r["exhaustive"]),
            "trace_steps_checked":sum(a["steps"] for r in rows for a in r["assignments"]),
            "negative_controls":negatives,"scope":"finite queue-trace refinement experiment; not a proof of arbitrary Python execution"}
