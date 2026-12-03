"""Read-only, replay-gated projection of a ProofDiscovery agenda into TGA.

A modeled route is a planning hint; it never admits or proves the root.
The trusted single-writer theorem-memory model remains in force.
"""
import json

from remetheon.memory.proof_discovery import logical_routes, subgraph
from remetheon.memory.theorem_memory import ReplayFailure, _contract, _digest, _id
from remetheon.proof_analysis.gap_analysis import Claim
from remetheon.proof_analysis.recursive_gaps import analyze_recursive
from remetheon.proof_analysis.tga_engine import Limits, ResourceLimitError, minimal_blockers


def snapshot(plan, *, limits=None, max_replays=1000):
    """Fresh diagnostics over one SQLite read transaction.

    Bounds count top-level replay calls, not all transitive kernel work.
    Exhaustion raises; the report is not a theorem or a proof certificate.
    """
    limits = Limits() if limits is None else limits
    if type(max_replays) is not int or max_replays < 1:
        raise ValueError("max_replays must be a positive integer")
    db = plan.db
    if db.in_transaction:
        raise ValueError("snapshot requires no active transaction")
    db.execute("BEGIN")
    try:
        return _snapshot(plan, limits, max_replays)
    finally:
        db.rollback()


def _snapshot(plan, limits, max_replays):
    db, project, profile = plan.db, plan.project, plan.profile
    for table, bound in (("discovery_goal", limits.max_nodes),
                         ("discovery_route", limits.max_edges)):
        count = db.execute("SELECT count(*) FROM " + table + " WHERE project=?",
                           (project,)).fetchone()[0]
        if count > bound:
            raise ResourceLimitError("agenda snapshot row limit exceeded")
    goals, pointers, contracts, goal_order, expanded_goals = {}, {}, {}, {}, {}
    for seq, gid, raw, expanded, proof in db.execute(
            "SELECT rowid,id,graph,expanded,proof FROM discovery_goal WHERE project=? ORDER BY id",
            (project,)):
        graph = json.loads(raw)
        claim = _contract(profile, graph)
        if claim["id"] != gid or expanded not in (0, 1):
            raise ValueError("corrupt discovery goal")
        if proof is not None:
            _id(proof)
        goals[gid], pointers[gid], contracts[gid] = graph, proof, claim
        goal_order[gid], expanded_goals[gid] = seq, expanded
    if plan.root not in goals or _digest({"profile": profile, "root": plan.root}) != project:
        raise ValueError("missing or mismatched project root")

    # Validate every stored route, including disconnected and rejected rows.
    routes = []
    edges = 0
    for seq, rid, gid, raw, state in db.execute(
            "SELECT rowid,id,goal,recipe,state FROM discovery_route WHERE project=? ORDER BY id",
            (project,)):
        recipe = json.loads(raw)
        if (type(recipe) is not dict or set(recipe) != {"kind", "goals", "function"}
                or gid not in goals or state not in ("pending", "rejected")
                or _digest({"goal": gid, "recipe": recipe}) != rid):
            raise ValueError("corrupt discovery route")
        children = recipe["goals"]
        if type(children) is not list or not children or any(
                type(child) is not str or child not in goals for child in children):
            raise ValueError("invalid discovery route children")
        edges += len(children)
        if edges > limits.max_edges:
            raise ResourceLimitError("agenda snapshot edge limit exceeded")
        if recipe["kind"] == "apply":
            if len(children) != 1:
                raise ValueError("invalid implication arity")
            _id(recipe["function"])
        else:
            expected = [(kind, [_contract(profile, child)["id"] for child in graphs])
                        for kind, graphs in logical_routes(goals[gid])]
            if recipe["function"] is not None or (recipe["kind"], children) not in expected:
                raise ValueError("logical route does not match its goal")
        routes.append((seq, rid, gid, recipe, state))

    cache = {}
    def replay(rid):
        if rid not in cache:
            if len(cache) >= max_replays:
                raise ResourceLimitError("agenda snapshot replay limit exceeded")
            try:
                item = plan.memory.replay(rid)
                valid = (item["id"] == rid and item["record"]["profile"] == profile
                         and item["term"] is not None
                         and item["evidence"].get("status") == "kernel_checked"
                         and all(item["evidence"].get(k) == v for k, v in
                                 _contract(profile, item["record"]["graph"]).items()))
                cache[rid] = item if valid else None
            except (ValueError, ReplayFailure):
                cache[rid] = None
        return cache[rid]

    verified, unusable = {}, {}
    for gid, rid in pointers.items():
        if rid is None:
            continue
        item = replay(rid)
        if item is not None and item["evidence"]["id"] == gid:
            verified[gid] = rid
        else:
            unusable[gid] = rid

    retained = {gid: [] for gid in goals}
    excluded, retained_details = {}, []
    for seq, rid, gid, recipe, state in routes:
        if state == "rejected":
            excluded[rid] = "rejected"
            continue
        if gid in verified:
            excluded[rid] = "goal_already_replayed"
            continue
        if recipe["kind"] == "apply":
            item = replay(recipe["function"])
            if item is None:
                excluded[rid] = "function_replay_unusable"
                continue
            f = item["record"]["graph"]
            top = f["nodes"][f["root"]]
            if (top["op"] != "arrow"
                    or _contract(profile, subgraph(f, top["right"]))["goal"] != contracts[gid]["goal"]
                    or _contract(profile, subgraph(f, top["left"]))["id"] != recipe["goals"][0]):
                raise ValueError("implication route does not match its goal")
        retained[gid].append(tuple(recipe["goals"]))
        retained_details.append({"route": rid, "goal": gid, "recipe": recipe, "order": seq})

    graph = {}
    for gid, contract in contracts.items():
        label = contract["goal"]
        if gid in verified:
            graph[gid] = Claim(label, "established_external",
                               note="Exact exportable proof replayed in snapshot")
        elif retained[gid]:
            graph[gid] = Claim(label, "derived", tuple(retained[gid]),
                               "Pending modeled routes; final proof still needs replay")
        else:
            graph[gid] = Claim(label, "open", note="No retained route; independent proof needed")
    result = analyze_recursive(graph, plan.root, limits=limits)
    result["minimal_blocking_sets"] = minimal_blockers(
        result["minimal_completion_sets"], limits=limits)
    # Scheduling metadata is derived in the same read transaction. No caller
    # supplied snapshot is ever accepted as a proof or execution authority.
    pending = [{"goal": gid, "order": goal_order[gid]} for gid in goals
               if not expanded_goals[gid] and pointers[gid] is None]
    ready = [dict(r, goal_order=goal_order[r["goal"]]) for r in retained_details
             if pointers[r["goal"]] is None and
             all(g in verified for g in r["recipe"]["goals"])]
    progress = (sum(expanded_goals.values()) + sum(p is not None for p in pointers.values())
                + sum(state == "rejected" for _, _, _, _, state in routes))
    return {
        "schema": "mathos.discovery-gap-snapshot/v1", "project": project,
        "profile": profile, "root": plan.root,
        "root_proof_status": ("kernel_checked" if plan.root in verified else
                              "unusable_pointer" if plan.root in unusable else "no_pointer"),
        "verified_goals": verified, "unusable_proof_pointers": unusable,
        "excluded_routes": excluded, "replay_calls": len(cache),
        "open_goals": {gid: c.label for gid, c in graph.items() if c.state == "open"},
        "planning": result,
        "scheduling": {"pending_expansions": pending, "ready_routes": ready,
                       "retained_routes": retained_details, "progress": progress},
        "scope": "Recorded routes only; modeled closure is not a root proof",
    }
