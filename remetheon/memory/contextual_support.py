"""Proof-support planning over the same syntactic rules as forward synthesis.

All record choices are explicit open support leaves in the model. Local
hypotheses and True are modeled seeds, not unconditional theorem facts.
No model result is kernel proof evidence.
"""
from remetheon.memory.contextual_composition import _forward_model, prove_with_records
from remetheon.memory.contextual_discovery import ContextualDiscovery
from remetheon.memory.theorem_memory import ReplayFailure, _contract, _id
from remetheon.proof_analysis.gap_analysis import Claim
from remetheon.proof_analysis.recursive_gaps import analyze_recursive
from remetheon.proof_analysis.tga_engine import Budget, Limits, ResourceLimitError


def record_supports(context, records, *, limits=None, max_replays=1000):
    """Return inclusion-minimal direct-record sets in a fixed finite model.

    Read-only snapshot, with exact replay of all selected records. The full
    formula universe is frozen even when a record is not chosen. A modeled
    support is not necessarily sufficient for the smaller concrete synthesis
    universe, so every proposed reduction must be checked separately.
    """
    if not isinstance(context, ContextualDiscovery):
        raise ValueError("expected ContextualDiscovery")
    if type(records) is not list or type(max_replays) is not int or max_replays < 1:
        raise ValueError("invalid record pool or replay limit")
    limits = Limits() if limits is None else limits
    budget = Budget(limits)
    ids = {}
    for rid in records:
        budget.tick()
        _id(rid)
        if rid not in ids and len(ids) >= min(limits.max_nodes, max_replays):
            raise ResourceLimitError("support record pool limit exceeded")
        ids[rid] = None
    ids = list(ids)
    mem, profile = context.memory, context.profile
    if mem.db.in_transaction:
        raise ValueError("record support snapshot requires no active transaction")
    mem.db.execute("BEGIN")
    try:
        graphs = []
        for rid in ids:
            budget.tick()
            item = mem.replay(rid)
            record = item["record"]
            if (item["id"] != rid or record["profile"] != profile or item["term"] is None
                    or item["evidence"].get("status") != "kernel_checked"
                    or any(item["evidence"].get(k) != v for k, v in
                           _contract(profile, record["graph"]).items())):
                raise ValueError("record is not exact and exportable")
            graphs.append(record["graph"])
        formulas, rules, target, local, seeds, _, keys = _forward_model(context, budget, graphs)
        routes = {k: set() for k in formulas}
        for head, _, args in rules:
            budget.tick(1 + len(args))
            routes[head].add(tuple("formula:" + a for a in args))
        claims = {}
        for rid, key in zip(ids, keys):
            budget.tick()
            leaf = "record:" + rid
            claims[leaf] = Claim(rid, "open")
            routes[key].add((leaf,))
        base = set(local) | seeds
        if len(claims) + len(formulas) > limits.max_nodes:
            raise ResourceLimitError("support graph node limit exceeded")
        for key in sorted(formulas):
            budget.tick()
            name = "formula:" + key
            if key in base:
                claims[name] = Claim(key, "established_external", note="local model seed only")
            else:
                # A formula with no source or inference route remains false
                # at the least fixed point; a self-loop encodes that bottom.
                alternatives = tuple(sorted(routes[key])) or ((name,),)
                claims[name] = Claim(key, "derived", alternatives)
        planning = analyze_recursive(claims, "formula:" + target, limits=limits)
        supports = [[leaf[len("record:"):] for leaf in support]
                    for support in planning["minimal_completion_sets"]]
        return {"schema": "mathos.record-supports/v1", "goal": context.goal_id,
                "records": ids, "minimal_record_sets": supports,
                "planning": planning, "construction_work_units": budget.work,
                "mathematical_certification": "NOT_CERTIFIED"}
    finally:
        mem.db.rollback()


def prove_guided(context, records, *, limits=None, max_replays=1000):
    """Try a minimum-cardinality modeled support, then the full original pool.

    No exhaustive subset search or global minimality claim. A planning
    resource failure falls back to the full pool; replay failure defers.
    Nondeferred failed reduced search falls back to the full pool. A deferred
    reduced attempt also tries the full pool, with the outcome recorded.
    Each phase uses the same configured limits separately, not a shared
    total kernel or work budget. Actual proof admission is unchanged.
    """
    if not isinstance(context, ContextualDiscovery):
        raise ValueError("expected ContextualDiscovery")
    if type(records) is not list or type(max_replays) is not int or max_replays < 1:
        raise ValueError("invalid record pool or replay limit")
    for rid in records:
        _id(rid)
    ids = list(dict.fromkeys(records))
    detail = {"policy": "minimum-modeled-support/v1", "pool_count": len(ids),
              "trials": [], "minimality_certification": "NOT_CERTIFIED"}
    try:
        plan = record_supports(context, ids, limits=limits, max_replays=max_replays)
        family = plan["minimal_record_sets"]
        detail.update(model_support_count=len(family), planning_work_units=plan["planning"]["work_units"],
                      construction_work_units=plan["construction_work_units"])
        if family:
            chosen = set(min(family, key=lambda s: (len(s), tuple(sorted(s)))))
            reduced = [rid for rid in ids if rid in chosen]
            if reduced != ids:
                result = prove_with_records(context, reduced, limits=limits, max_replays=max_replays)
                detail["trials"].append({"mode": "modeled_support", "records": reduced,
                                         "status": result["status"]})
                if result["status"] == "kernel_checked":
                    return {**result, "selection": detail}
    except ResourceLimitError:
        detail["planning_status"] = "resource_limit"
    except (ValueError, ReplayFailure):
        return {"goal": context.goal_id, "conclusion": context.target_id, "status": "deferred",
                "reason": "record_support_replay_failed", "selection": detail}
    result = prove_with_records(context, ids, limits=limits, max_replays=max_replays)
    detail["trials"].append({"mode": "full_pool", "records": ids, "status": result["status"]})
    return {**result, "selection": detail}
