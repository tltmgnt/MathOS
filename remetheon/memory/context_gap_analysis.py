"""Read-only contextual completion planning over a finite closed formula model.

Local hypotheses are distinguished open support leaves, not admitted facts.
Replayable explicit records may seed the model. No report establishes a theorem.
"""
from remetheon.memory.proof_discovery import subgraph
from remetheon.memory.theorem_memory import INIT_PROFILE, ReplayFailure, _contract, _digest, _id
from remetheon.proof_analysis.completion_algebra import residual_completions
from remetheon.proof_analysis.gap_analysis import Claim
from remetheon.proof_analysis.recursive_gaps import analyze_recursive
from remetheon.proof_analysis.tga_engine import Budget, Limits, ResourceLimitError


def context_gaps(memory, hypotheses, conclusion, *, records=None,
                 profile=INIT_PROFILE, limits=None, max_replays=1000):
    """Model AND/OR introduction, AND projection and implication application.

    Explicit record IDs are a caller-selected finite retrieval pool. Replay is
    fresh and transitive. Only same-profile exportable exact records count as
    global modeled seeds. Every other formula has an independent-proof
    alternative; local hypotheses have a separate context-support alternative.

    Reports are relative to this incomplete syntactic model, not a complete
    logic decision procedure. Inputs must denote closed propositions; syntax
    is validated here but the kernel is the type authority for actual proofs.
    Count construction, solver and residual work under separate Limits
    instances, not as a shared wall-time/memory/kernel budget.
    """
    if type(hypotheses) is not list:
        raise ValueError("hypotheses must be an ordered list")
    if records is None:
        records = []
    if type(records) is not list:
        raise ValueError("records must be a list of theorem IDs")
    if type(max_replays) is not int or max_replays < 1:
        raise ValueError("max_replays must be a positive integer")
    limits = Limits() if limits is None else limits
    budget = Budget(limits)
    for rid in records:
        budget.tick()
        _id(rid)
    ids = list(dict.fromkeys(records))
    if len(ids) > max_replays:
        raise ResourceLimitError("context replay limit exceeded")
    if memory.db.in_transaction:
        raise ValueError("context snapshot requires no active transaction")
    memory.db.execute("BEGIN")
    try:
        return _project(memory, hypotheses, conclusion, ids, profile, limits, budget)
    finally:
        memory.db.rollback()


def _project(memory, hypotheses, conclusion, ids, profile, limits, budget):
    formulas, goals, pending, routes = {}, {}, [], {}
    verified, unavailable, local = {}, {}, {}
    edge_count = 0

    def intern(graph):
        contract = _contract(profile, graph)
        budget.tick(len(graph["nodes"]))
        key = "formula:" + _digest({"profile": profile, "goal": contract["goal"]})
        if key not in formulas:
            if len(formulas) >= limits.max_nodes:
                raise ResourceLimitError("context formula limit exceeded")
            formulas[key], goals[key] = graph, contract["goal"]
            routes[key] = set()
            pending.append(key)
        elif goals[key] != contract["goal"]:
            raise ValueError("context formula identity collision")
        return key

    def route(key, *premises):
        nonlocal edge_count
        budget.tick(len(premises))
        if premises not in routes[key]:
            edge_count += len(premises)
            if edge_count > limits.max_edges:
                raise ResourceLimitError("context route edge limit exceeded")
            routes[key].add(premises)

    target = intern(conclusion)
    for index, hypothesis in enumerate(hypotheses):
        key = intern(hypothesis)
        local.setdefault(key, []).append(index)
    for rid in ids:
        budget.tick()
        try:
            item = memory.replay(rid)
            record = item["record"]
            if record["profile"] != profile:
                raise ValueError("different theorem profile")
            claim = _contract(profile, record["graph"])
            if (item["id"] != rid or item["term"] is None
                    or item["evidence"].get("status") != "kernel_checked"
                    or any(item["evidence"].get(k) != v for k, v in claim.items())):
                raise ValueError("not an exact exportable proof")
        except (ValueError, ReplayFailure):
            unavailable[rid] = "not_usable_in_snapshot"
            continue
        key = intern(record["graph"])
        verified.setdefault(key, []).append(rid)

    logical = set()
    while pending:
        key = pending.pop()
        graph = formulas[key]
        top = graph["nodes"][graph["root"]]
        budget.tick(len(graph["nodes"]))
        op = top["op"]
        if top == {"op": "const", "name": "True"}:
            logical.add(key)
        if op not in ("and", "or", "arrow"):
            continue
        left, right = (intern(subgraph(graph, top[k])) for k in ("left", "right"))
        if op == "and":
            route(key, left, right)
            route(left, key)
            route(right, key)
        elif op == "or":
            route(key, left)
            route(key, right)
        else:
            route(right, key, left)

    claims, local_leaves, independent_leaves = {}, {}, {}

    def add(key, claim):
        budget.tick()
        if key not in claims and len(claims) >= limits.max_nodes:
            raise ResourceLimitError("context graph node limit exceeded")
        claims[key] = claim

    for key in sorted(formulas):
        if key in local:
            leaf = "context:" + key
            local_leaves[leaf] = {"formula": goals[key], "indices": local[key]}
            add(leaf, Claim(goals[key], "open", note="local hypothesis only"))
            route(key, leaf)
        if key in verified or key in logical:
            add(key, Claim(goals[key], "established_external",
                           note="modeled replayed record or True introduction"))
            continue
        leaf = "independent:" + key
        independent_leaves[leaf] = {"formula": goals[key], "graph": formulas[key]}
        add(leaf, Claim(goals[key], "open", note="independent proof still required"))
        route(key, leaf)
        add(key, Claim(goals[key], "derived", tuple(sorted(routes[key]))))

    result = analyze_recursive(claims, target, limits=limits)
    family = result["minimal_completion_sets"]
    local_ids = set(local_leaves)
    supports = [s for s in family if set(s) <= local_ids]
    remaining = residual_completions(family, sorted(local_ids), limits=limits)
    return {
        "schema": "mathos.context-gap-snapshot/v1",
        "profile": profile,
        "conclusion_id": _contract(profile, conclusion)["id"],
        "local_hypotheses": local_leaves,
        "independent_obligations": independent_leaves,
        "verified_records": verified,
        "unusable_records": unavailable,
        "logical_seed_formulas": sorted(logical),
        "replay_calls": len(ids),
        "construction_work_units": budget.work,
        "mixed_completion_sets": family,
        "minimal_context_supports": supports,
        "remaining_independent_sets": remaining,
        "model_status": ("MODEL_CLOSED_WITH_CONTEXT" if remaining == [[]]
                         else "MODEL_ADDITIONAL_PROOFS"),
        "planning": result,
        "mathematical_certification": "NOT_CERTIFIED",
    }
