"""Context-guided, replay-gated specialization of existing theorem schemas.

The existing first-order matcher proposes closed arguments from a finite
contextual anchor set. This layer never promotes a matched consequent
without the entire conditional instance and a checked proof of it.
"""
from mathos.memory.contextual_composition import prove_with_records
from mathos.memory.contextual_discovery import ContextualDiscovery
from mathos.memory.proof_discovery import subgraph
from mathos.memory.theorem_memory import ReplayFailure, _append, _contract, _id
from mathos.memory.theorem_schema import _BIND, _REFS, _match
from mathos.proof_analysis.tga_engine import Budget, Limits, ResourceLimitError


def _positive_int(value, label):
    if type(value) is not int or value < 1:
        raise ValueError(label + " must be a positive integer")


def _anchors(context, budget):
    """Freeze closed propositional subformulas; do not generate new anchors."""
    pending = [context._conclusion, *context._hypotheses]
    seen = {}
    while pending:
        graph = pending.pop()
        budget.tick(len(graph["nodes"]))
        name = _contract(context.profile, graph)["goal"]
        if name in seen:
            continue
        if len(seen) >= budget.limits.max_nodes:
            raise ResourceLimitError("schema anchor limit exceeded")
        seen[name] = graph
        top = graph["nodes"][graph["root"]]
        if top["op"] in ("and", "or", "arrow", "iff"):
            pending.extend(subgraph(graph, top[k]) for k in ("left", "right"))
        elif top["op"] == "not":
            pending.append(subgraph(graph, top["arg"]))
    return [seen[k] for k in sorted(seen)]


def _matrix(schema, budget):
    """A distinct leading forall telescope with a binder-free matrix."""
    root, nodes, params = schema["root"], schema["nodes"], []
    while nodes[root]["op"] == "forall":
        budget.tick()
        binder = nodes[root]["binder"]
        if binder in params:
            return None
        params.append(binder)
        root = nodes[root]["body"]
    if not params:
        return None
    body = subgraph(schema, root)
    budget.tick(len(body["nodes"]))
    if any(n["op"] in _BIND or (n["op"] == "var" and n["binder"] not in params)
           for n in body["nodes"]):
        return None
    return params, body


def _instantiate(body, params, args, profile, budget):
    """Substitute closed arguments in a binder-free DAG, preserving sharing."""
    nodes, mapping, replacements = [], {}, {}

    def room(count):
        budget.tick(count)
        if len(nodes) + count > budget.limits.max_nodes:
            raise ResourceLimitError("schema instance node limit exceeded")

    for p, arg in zip(params, args):
        room(len(arg["nodes"]))
        _contract(profile, arg)
        replacements[p] = _append(nodes, arg)
    for i, old in enumerate(body["nodes"]):
        budget.tick()
        if old["op"] == "var":
            mapping[i] = replacements[old["binder"]]
            continue
        room(1)
        node = dict(old)
        for k in _REFS:
            if k in node:
                node[k] = mapping[node[k]]
        if "args" in node:
            node["args"] = [mapping[j] for j in node["args"]]
        mapping[i] = len(nodes)
        nodes.append(node)
    result = {"nodes": nodes, "root": mapping[body["root"]]}
    _contract(profile, result)
    return result


def _patterns(body):
    """Match the whole matrix or any successive consequent of an arrow."""
    root = body["root"]
    yield root
    while body["nodes"][root]["op"] == "arrow":
        root = body["nodes"][root]["right"]
        yield root


def specialize_contextual(context, *, limits=None, max_candidates=1000,
                          max_attempts=1000):
    """Retrieve indexed schemas and construct exact checked instances.

    Candidate and attempt limits are configurable. The work counter charges
    inputs to matching, not every internal matcher operation or kernel step.
    The frozen inventory and anchors exclude instances generated in this call.
    Any parameter absent from an individual anchor match is not guessed.
    A rejected instance is not a negative mathematical result.
    """
    if not isinstance(context, ContextualDiscovery):
        raise ValueError("expected ContextualDiscovery")
    _positive_int(max_candidates, "max_candidates")
    _positive_int(max_attempts, "max_attempts")
    mem, profile = context.memory, context.profile
    if mem.db.in_transaction:
        raise ValueError("schema search requires no active transaction")
    budget = Budget(Limits() if limits is None else limits)
    instances, observations, tried = [], [], set()
    inventory = []
    try:
        for rid in mem.schema_candidates(profile=profile):
            budget.tick()
            if len(inventory) >= max_candidates:
                raise ResourceLimitError("schema candidate limit exceeded")
            inventory.append(_id(rid))
        anchors = _anchors(context, budget)
        for rid in inventory:
            budget.tick()
            try:
                source = mem.replay(rid)
                record = source["record"]
                if record["profile"] != profile or source["id"] != rid or source["term"] is None:
                    raise ValueError("not an exportable same-profile schema")
                contract = _contract(profile, record["graph"])
                if (source["evidence"].get("status") != "kernel_checked"
                        or any(source["evidence"].get(k) != v for k, v in contract.items())):
                    raise ValueError("schema replay identity mismatch")
            except ReplayFailure as exc:
                if exc.report.get("status") in ("deferred", "unavailable"):
                    return {"status": "deferred", "reason": "schema_replay_unavailable",
                            "instances": instances, "observations": observations}
                observations.append({"schema": rid, "status": "replay_rejected"})
                continue
            except ValueError:
                observations.append({"schema": rid, "status": "unusable_schema"})
                continue
            budget.tick(len(record["graph"]["nodes"]))
            matrix = _matrix(record["graph"], budget)
            if matrix is None:
                observations.append({"schema": rid, "status": "unsupported_telescope"})
                continue
            params, body = matrix
            for anchor in anchors:
                for start in _patterns(body):
                    budget.tick(len(body["nodes"]) + len(anchor["nodes"]))
                    matched = _match(body, start, anchor, metas=params, profile=profile)
                    if matched is None or any(p not in matched for p in params):
                        continue
                    args = [matched[p] for p in params]
                    graph = _instantiate(body, params, args, profile, budget)
                    goal_id = _contract(profile, graph)["id"]
                    key = (rid, goal_id, tuple(_contract(profile, a)["id"] for a in args))
                    if key in tried:
                        continue
                    if len(tried) >= max_attempts:
                        raise ResourceLimitError("schema specialization attempt limit exceeded")
                    tried.add(key)
                    try:
                        proof = mem.specialize(graph, rid, args, profile=profile)
                        item = mem.replay(proof)
                        if (item["id"] != proof or item["term"] is None
                                or item["record"]["profile"] != profile
                                or item["record"]["dependencies"] != [rid]
                                or item["evidence"].get("status") != "kernel_checked"
                                or any(item["evidence"].get(k) != v
                                       for k, v in _contract(profile, graph).items())):
                            raise ValueError("specialization replay mismatch")
                    except ReplayFailure as exc:
                        if exc.report.get("status") in ("deferred", "unavailable"):
                            return {"status": "deferred", "reason": "specialization_unavailable",
                                    "instances": instances, "observations": observations}
                        observations.append({"schema": rid, "goal": goal_id,
                                             "status": "candidate_rejected"})
                        continue
                    except ValueError:
                        observations.append({"schema": rid, "goal": goal_id,
                                             "status": "candidate_unusable"})
                        continue
                    instances.append({"schema": rid, "proof": proof, "goal": goal_id,
                                      "graph": graph, "arguments": args})
    except ResourceLimitError:
        return {"status": "deferred", "reason": "resource_limit",
                "instances": instances, "observations": observations}
    return {"status": "complete", "instances": instances, "observations": observations,
            "candidates": len(inventory), "attempts": len(tried), "work_units": budget.work}


def prove_with_schemas(context, *, records=None, limits=None, max_candidates=1000,
                       max_attempts=1000, max_replays=1000):
    """Specialize schemas, then use checked whole instances in contextual search."""
    if records is None:
        records = []
    if type(records) is not list:
        raise ValueError("records must be a list")
    _positive_int(max_replays, "max_replays")
    for rid in records:
        _id(rid)
    report = specialize_contextual(context, limits=limits, max_candidates=max_candidates,
                                   max_attempts=max_attempts)
    if report["status"] == "deferred":
        return {"status": "deferred", "reason": report["reason"], "specialization": report}
    result = prove_with_records(context, records + [i["proof"] for i in report["instances"]],
                                limits=limits, max_replays=max_replays)
    return {**result, "specialization": report}
