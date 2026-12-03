"""Context-guided, replay-gated specialization of existing theorem schemas.

The existing first-order matcher proposes closed arguments from a finite
contextual anchor set. This layer never promotes a matched consequent
without the entire conditional instance and a checked proof of it.
"""
from remetheon.memory.contextual_composition import prove_with_records
from remetheon.memory.contextual_discovery import ContextualDiscovery
from remetheon.memory.proof_discovery import subgraph
from remetheon.memory.theorem_memory import ReplayFailure, _append, _contract, _id
from remetheon.memory.theorem_schema import _BIND, _REFS, _match, alpha_equal
from remetheon.proof_analysis.tga_engine import Budget, Limits, ResourceLimitError


def _positive_int(value, label):
    if type(value) is not int or value < 1:
        raise ValueError(label + " must be a positive integer")


def _anchors(context, budget, extra_anchors=()):
    """Freeze closed propositional subformulas; do not generate new anchors."""
    pending = [context._conclusion, *context._hypotheses, *extra_anchors]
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


def _matrix(schema, budget, *, scoped=False):
    """Extract a distinct leading telescope from a validated closed schema."""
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
    if not scoped and any(n["op"] in _BIND or (n["op"] == "var" and n["binder"] not in params)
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


def _instantiate_scoped(body, params, args, profile, budget):
    """Substitute closed terms for free outer parameters, respecting scope.

    The matrix comes from a validated closed schema. A binder masks its
    own identifier only in its body, not in its domain. Copy closed
    arguments once; they cannot acquire free variables under a binder.
    Memoize by (node, masked parameter IDs), not node alone, since shared
    DAG nodes can occur both inside and outside a shadowing binder.
    """
    if len(params) != len(args) or len(set(params)) != len(params):
        raise ValueError("expected distinct fully assigned parameters")
    nodes, replacements, memo = [], {}, {}
    parameters = frozenset(params)

    def room(count):
        budget.tick(count)
        if len(nodes) + count > budget.limits.max_nodes:
            raise ResourceLimitError("scoped instance node limit exceeded")

    for p, arg in zip(params, args):
        room(len(arg["nodes"]))
        _contract(profile, arg)
        replacements[p] = _append(nodes, arg)

    root = (body["root"], frozenset())
    pending = [(root, False)]
    while pending:
        state, done = pending.pop()
        budget.tick(1 + len(state[1]))
        if state in memo:
            continue
        i, masked = state
        old = body["nodes"][i]
        if not done and len(memo) >= budget.limits.max_retained_sets:
            raise ResourceLimitError("scoped instance state limit exceeded")
        if old["op"] == "var" and old["binder"] in parameters - masked:
            memo[state] = replacements[old["binder"]]
            continue

        def child(key, j):
            scope = masked
            if key == "body" and old["op"] in _BIND and old["binder"] in parameters:
                scope = masked | {old["binder"]}
            return j, scope

        refs = [(k, child(k, old[k])) for k in _REFS if k in old]
        argstates = [child("args", j) for j in old.get("args", [])]
        budget.tick(len(refs) + len(argstates))
        if not done:
            pending.append((state, True))
            pending.extend((s, False) for _, s in refs if s not in memo)
            pending.extend((s, False) for s in argstates if s not in memo)
            continue
        if len(memo) >= budget.limits.max_retained_sets:
            raise ResourceLimitError("scoped instance state limit exceeded")
        room(1)
        node = dict(old)
        for k, s in refs:
            node[k] = memo[s]
        if "args" in old:
            node["args"] = [memo[s] for s in argstates]
        memo[state] = len(nodes)
        nodes.append(node)
    result = {"nodes": nodes, "root": memo[root]}
    _contract(profile, result)
    return result


def _patterns(body):
    """Match the whole matrix or any successive consequent of an arrow."""
    root = body["root"]
    yield root
    while body["nodes"][root]["op"] == "arrow":
        root = body["nodes"][root]["right"]
        yield root


def _joint_patterns(body):
    """Additional propositional subpatterns, including conditional premises.

    Do not match arithmetic subterms as propositions. A naked metavariable
    is not a useful additional anchor: retain the old full-match path for it.
    """
    pending, seen = [body["root"]], set()
    while pending:
        root = pending.pop()
        if root in seen:
            continue
        seen.add(root)
        node = body["nodes"][root]
        if node["op"] != "var":
            yield root
        if node["op"] in ("and", "or", "arrow", "iff"):
            pending.extend(node[k] for k in ("left", "right"))
        elif node["op"] == "not":
            pending.append(node["arg"])


def _joint_bindings(partials, params, profile, budget):
    """Enumerate compatible unions of a finite stream of partial bindings.

    Keys use rendered closed syntax, ignoring irrelevant DAG layout. Shared
    parameter values must be alpha-equivalent; no definitional unification.
    Keep one representative per rendered key, and never infer absent values.
    The retained frontier includes the empty binding and complete bindings.
    A complete binding needs no further extension.
    """
    params = tuple(params)
    states = {(): {}}

    def key(binding):
        result = []
        for p in params:
            if p in binding:
                budget.tick(len(binding[p]["nodes"]))
                result.append((p, _contract(profile, binding[p])["goal"]))
        return tuple(result)

    for piece in partials:
        budget.tick(1 + len(piece))
        if not piece or any(p not in params for p in piece):
            continue
        # Snapshot before this piece so each subset is considered once.
        for left in list(states.values()):
            budget.tick(1 + len(left) + len(piece))
            if len(left) == len(params):
                continue
            compatible = True
            for p in left.keys() & piece.keys():
                budget.tick(len(left[p]["nodes"]) + len(piece[p]["nodes"]))
                if not alpha_equal(left[p], piece[p], profile=profile):
                    compatible = False
                    break
            if not compatible:
                continue
            joined = dict(piece)
            joined.update(left)
            signature = key(joined)
            if signature in states:
                continue
            if len(states) >= min(budget.limits.max_frontier,
                                  budget.limits.max_retained_sets):
                raise ResourceLimitError("schema binding frontier limit exceeded")
            states[signature] = joined
            if len(joined) == len(params):
                yield [joined[p] for p in params]


def _argument_candidates(body, params, anchors, profile, budget, multi_anchor):
    if not multi_anchor:
        for anchor in anchors:
            for start in _patterns(body):
                budget.tick(len(body["nodes"]) + len(anchor["nodes"]))
                matched = _match(body, start, anchor, metas=params, profile=profile)
                if matched is not None and all(p in matched for p in params):
                    yield [matched[p] for p in params]
        return

    original = set(_patterns(body))
    patterns = sorted(original | set(_joint_patterns(body)))

    def partials():
        for anchor in anchors:
            for start in patterns:
                budget.tick(len(body["nodes"]) + len(anchor["nodes"]))
                matched = _match(body, start, anchor, metas=params, profile=profile)
                if not matched:
                    continue
                if body["nodes"][start]["op"] == "var" and not (
                        start in original and all(p in matched for p in params)):
                    continue
                yield matched

    yield from _joint_bindings(partials(), params, profile, budget)


def specialize_contextual(context, *, limits=None, max_candidates=1000,
                          max_attempts=1000, multi_anchor=False, scoped=False,
                          schema_records=None, extra_anchors=()):
    """Retrieve indexed schemas and construct exact checked instances.

    Candidate and attempt limits are configurable. The work counter charges
    inputs to matching, not every internal matcher operation or kernel step.
    The frozen inventory and anchors exclude instances generated in this call.
    By default every parameter must be inferred by one anchor. Opt-in
    multi_anchor combines compatible partial substitutions across anchors.
    No parameter absent from the combined matches is guessed. Opt-in scoped
    substitution permits nested binders; arguments remain closed and Lean
    checks all dependent types. No open-argument inference is performed.
    Optional schema_records freezes an explicit source list. Extra closed
    anchors are syntax hints only, never hypotheses or proof records.
    A rejected instance is not a negative mathematical result.
    """
    if not isinstance(context, ContextualDiscovery):
        raise ValueError("expected ContextualDiscovery")
    if type(multi_anchor) is not bool or type(scoped) is not bool:
        raise ValueError("multi_anchor and scoped must be boolean")
    _positive_int(max_candidates, "max_candidates")
    _positive_int(max_attempts, "max_attempts")
    mem, profile = context.memory, context.profile
    if mem.db.in_transaction:
        raise ValueError("schema search requires no active transaction")
    budget = Budget(Limits() if limits is None else limits)
    instances, observations, tried = [], [], set()
    if schema_records is not None and type(schema_records) is not list:
        raise ValueError("schema_records must be a list or None")
    if not isinstance(extra_anchors, (list, tuple)):
        raise ValueError("extra_anchors must be a list or tuple")
    inventory, seen_ids = [], set()
    try:
        sources = mem.schema_candidates(profile=profile) if schema_records is None else schema_records
        for rid in sources:
            budget.tick()
            _id(rid)
            if rid in seen_ids:
                continue
            if len(inventory) >= min(max_candidates, budget.limits.max_nodes):
                raise ResourceLimitError("schema candidate limit exceeded")
            inventory.append(rid)
            seen_ids.add(rid)
        anchors = _anchors(context, budget, extra_anchors)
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
            matrix = _matrix(record["graph"], budget, scoped=scoped)
            if matrix is None:
                observations.append({"schema": rid, "status": "unsupported_telescope"})
                continue
            params, body = matrix
            for args in _argument_candidates(body, params, anchors, profile, budget, multi_anchor):
                graph = (_instantiate_scoped if scoped else _instantiate)(body, params, args, profile, budget)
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
                       max_attempts=1000, max_replays=1000, multi_anchor=False, scoped=False):
    """Specialize schemas, then use checked whole instances in contextual search."""
    if records is None:
        records = []
    if type(records) is not list:
        raise ValueError("records must be a list")
    _positive_int(max_replays, "max_replays")
    for rid in records:
        _id(rid)
    report = specialize_contextual(context, limits=limits, max_candidates=max_candidates,
                                   max_attempts=max_attempts, multi_anchor=multi_anchor, scoped=scoped)
    if report["status"] == "deferred":
        return {"status": "deferred", "reason": report["reason"], "specialization": report}
    result = prove_with_records(context, records + [i["proof"] for i in report["instances"]],
                                limits=limits, max_replays=max_replays)
    return {**result, "specialization": report}
