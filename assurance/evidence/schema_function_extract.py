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

