"""Read-only integrity audit of content-addressed theorem dependencies.

Recipe edges, not the rebuildable SQL index, define proof dependencies.
Structural checks never substitute for fresh native kernel replay.
"""
import json

from remetheon.memory.theorem_memory import (
    ReplayFailure, _contract, _dependencies, _digest, _id,
)
from remetheon.proof_analysis.research_cost import charge_work, limit_discovery_cost
from remetheon.proof_analysis.tga_engine import ResourceLimitError


_ERRORS=(ValueError, TypeError, KeyError, IndexError, ArithmeticError, AttributeError)


def _record(memory,rid):
    """Inspect even quarantined records, without making them usable proofs."""
    _id(rid)
    charge_work(1)
    row=memory.db.execute("SELECT profile,goal_id,body FROM theorem_record WHERE id=?",
                          (rid,)).fetchone()
    if row is None:
        raise ValueError("missing theorem record")
    profile,goal,raw=row
    charge_work(len(raw)+1)
    body=json.loads(raw)
    if (type(body) is not dict or set(body)!={"version","profile","graph","recipe","dependencies"}
            or body["version"]!="theorem-memory/v1" or _digest(body)!=rid
            or body["profile"]!=profile or _contract(profile,body["graph"])["id"]!=goal
            or _dependencies(body["recipe"])!=body["dependencies"]):
        raise ValueError("corrupt theorem identity or dependency recipe")
    return body,goal


def _node(memory,rid):
    body,goal=_record(memory,rid)
    deps=body["dependencies"]
    indexed=[]
    for child, in memory.db.execute("SELECT child FROM theorem_dependency WHERE parent=? ORDER BY child",
                                    (rid,)):
        charge_work(1)
        indexed.append(child)
    q=memory.db.execute("SELECT reason FROM theorem_quarantine WHERE id=?",(rid,)).fetchone()
    missing=sorted(set(deps)-set(indexed))
    extra=sorted(set(indexed)-set(deps))
    return {"id":rid,"profile":body["profile"],"goal":goal,"dependencies":deps,
            "missing_index_edges":missing,"extra_index_edges":extra,
            "quarantine":None if q is None else q[0]},body


def _walk(memory,root,cache):
    """Iterative DFS with explicit back-edge detection; no recursion ceiling."""
    active=set()
    visited=set()
    order=[]
    issues=[]
    stack=[(root,False,None)]
    while stack:
        rid,exit_node,parent=stack.pop()
        charge_work(1)
        if exit_node:
            active.remove(rid)
            visited.add(rid)
            order.append(rid)
            continue
        if rid in active:
            issues.append({"id":rid,"parent":parent,"kind":"cycle"})
            continue
        if rid in visited:
            # Check the incoming edge even for shared dependencies.
            if parent is not None and rid in cache and parent in cache:
                if cache[rid][0]["profile"]!=cache[parent][0]["profile"]:
                    issues.append({"id":rid,"parent":parent,"kind":"cross_profile"})
            continue
        try:
            if rid not in cache:
                cache[rid]=_node(memory,rid)
        except _ERRORS as exc:
            issues.append({"id":rid,"parent":parent,"kind":"invalid_record","reason":str(exc)})
            visited.add(rid)
            continue
        node,_=cache[rid]
        if parent is not None and node["profile"]!=cache[parent][0]["profile"]:
            issues.append({"id":rid,"parent":parent,"kind":"cross_profile"})
        if node["quarantine"] is not None:
            issues.append({"id":rid,"kind":"quarantined"})
        if node["missing_index_edges"] or node["extra_index_edges"]:
            issues.append({"id":rid,"kind":"index_mismatch"})
        active.add(rid)
        stack.append((rid,True,parent))
        for dep in reversed(node["dependencies"]):
            charge_work(1)
            stack.append((dep,False,rid))
    return order,issues


def audit(memory,roots,*,work_cap,check_cap):
    """Audit explicit roots and recipe-reachable records; do not mutate memory.

    One shared cooperative allowance covers structural work and replay.
    Each structurally clean root is freshly replayed by the native
    memory API, including all transitive dependencies. Index corruption
    is reported even if the authoritative recipe could still replay.
    No status here establishes falsity of a mathematical proposition.
    """
    if memory.db.in_transaction:
        raise ValueError("idle theorem memory required")
    if type(roots) is not list or not roots:
        raise ValueError("nonempty explicit root roster required")
    roots=[_id(r) for r in roots]
    if len(set(roots))!=len(roots):
        raise ValueError("duplicate audit root")
    cache={}
    reports=[]
    with limit_discovery_cost(work_cap=work_cap,check_cap=check_cap) as grant:
        for root in roots:
            row={"root":root,"reachable":[],"issues":[]}
            try:
                order,issues=_walk(memory,root,cache)
                row.update(reachable=order,issues=issues)
                kinds={x["kind"] for x in issues}
                if kinds-{"quarantined","index_mismatch"}:
                    row["status"]="structural_error"
                elif "quarantined" in kinds:
                    row["status"]="quarantine_blocked"
                elif "index_mismatch" in kinds:
                    row["status"]="index_inconsistent"
                elif not check_cap:
                    row["status"]="structural_only"
                else:
                    checked=memory.replay(root)
                    body=cache[root][1]
                    claim=_contract(body["profile"],body["graph"])
                    if (checked["id"]!=root or checked["record"]!=body
                            or checked["evidence"].get("status")!="kernel_checked"
                            or any(checked["evidence"].get(k)!=v for k,v in claim.items())):
                        raise ValueError("fresh root replay binding mismatch")
                    row.update(status="kernel_checked",goal=claim["id"])
            except ResourceLimitError:
                row.update(status="deferred",reason="resource_limit")
            except ReplayFailure as exc:
                row.update(status="replay_unconfirmed",
                           checker_status=exc.report.get("status","unknown"))
            except _ERRORS as exc:
                row.update(status="replay_error",reason=str(exc))
            reports.append(row)
        usage=grant.snapshot()
    payload={"version":"theorem-dependency-audit/v1","roots":roots,
             "records":[cache[r][0] for r in sorted(cache)],"reports":reports,"usage":usage}
    return {**payload,"digest":_digest(payload)}


def impacted(report,rid):
    """Historical affected-root query, never live proof evidence."""
    _id(rid)
    payload={k:v for k,v in report.items() if k!="digest"}
    if (report.get("version")!="theorem-dependency-audit/v1"
            or report.get("digest")!=_digest(payload)):
        raise ValueError("audit report digest mismatch")
    return [row["root"] for row in report["reports"]
            if rid==row["root"] or rid in row["reachable"]
            or any(issue["id"]==rid for issue in row["issues"])]
