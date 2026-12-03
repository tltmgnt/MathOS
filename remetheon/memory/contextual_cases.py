"""Scoped, finite contextual case analysis.

Proof terms are closed lambdas. Each branch keeps the original context
and adds its own disjunct; recombination uses the original disjunction
and both discharged branch terms. No branch fact enters theorem memory.
Search is incomplete: default mode splits explicit top-level hypotheses.
Opt-in inferred mode may also split a forward-derived disjunction.
"""
from remetheon.memory.contextual_composition import _forward_term, prove_with_records
from remetheon.memory.contextual_discovery import ContextualDiscovery
from remetheon.memory.proof_discovery import subgraph
from remetheon.memory.theorem_memory import _append, _contract
from remetheon.proof_analysis.tga_engine import Budget, Limits, ResourceLimitError


def _join(hypotheses, index, left, right, branch_left, branch_right, goal, profile, budget,
          major=None):
    """Compose closed branch proofs of Γ,A→goal and Γ,B→goal via Or.elim."""
    nodes = []

    def emit(node):
        budget.tick()
        if len(nodes) >= budget.limits.max_nodes:
            raise ResourceLimitError("case proof node limit exceeded")
        nodes.append(node)
        return len(nodes)-1

    def copy(graph):
        count = len(graph["nodes"])
        budget.tick(count)
        if len(nodes)+count > budget.limits.max_nodes:
            raise ResourceLimitError("case proof node limit exceeded")
        return _append(nodes, graph)

    domains = [copy(h) for h in hypotheses]
    variables = [emit({"op": "var", "binder": i}) for i in range(len(domains))]
    binder = len(domains)

    def discharge(disjunct, proof):
        domain = copy(disjunct)
        fn = copy(proof)
        branch = emit({"op": "var", "binder": binder})
        body = emit({"op": "app", "fn": fn, "args": variables+[branch]})
        body = emit({"op": "ascribe", "left": body, "right": copy(goal)})
        return emit({"op": "lambda", "binder": binder, "domain": domain, "body": body})

    a = discharge(left, branch_left)
    b = discharge(right, branch_right)
    fn = emit({"op": "const", "name": "Or.elim"})
    if major is None:
        disjunction = variables[index]
    else:
        disjunction = copy(major)
        if variables:
            disjunction = emit({"op": "app", "fn": disjunction, "args": variables})
    root = emit({"op": "app", "fn": fn, "args": [disjunction, a, b]})
    root = emit({"op": "ascribe", "left": root, "right": copy(goal)})
    for i in reversed(range(len(domains))):
        root = emit({"op": "lambda", "binder": i, "domain": domains[i], "body": root})
    term = {"nodes": nodes, "root": root}
    _contract(profile, term)
    return term


def case_term(context, *, limits=None, budget=None, inferred=False):
    """Propose a closed term using forward reasoning and recursive case splits.

    Explicit iterative DFS. Along a path a rendered disjunction is split
    at most once, and new hypotheses are proper disjunct subformulas.
    In inferred mode the major may be a closed forward proof rather than
    a local variable. New disjuncts come from the finite original subformula
    universe. All tasks and forward searches share one charged-work budget.
    Limits apply to individual graph sizes and retained task/result counts;
    they do not measure all CPU, rendering, memory or kernel time.
    None means search failure; exhaustion raises ResourceLimitError.
    """
    if not isinstance(context, ContextualDiscovery):
        raise ValueError("expected ContextualDiscovery")
    if type(inferred) is not bool:
        raise ValueError("inferred must be boolean")
    if budget is not None and limits is not None:
        raise ValueError("specify budget or limits, not both")
    budget = budget if budget is not None else Budget(Limits() if limits is None else limits)
    profile = context.profile
    hypotheses = list(context._hypotheses)
    goal = context._conclusion
    while goal["nodes"][goal["root"]]["op"] == "arrow":
        budget.tick(len(goal["nodes"]))
        top = goal["nodes"][goal["root"]]
        hypotheses.append(subgraph(goal, top["left"]))
        goal = subgraph(goal, top["right"])
    tasks = [("solve", hypotheses, frozenset())]
    results = []
    while tasks:
        budget.tick()
        if len(tasks)+len(results) > budget.limits.max_retained_sets:
            raise ResourceLimitError("case task retention limit exceeded")
        task = tasks.pop()
        if task[0] == "join":
            _, hs, index, left, right, major = task
            branch_right, branch_left = results.pop(), results.pop()
            results.append(_join(hs, index, left, right, branch_left, branch_right,
                                 goal, profile, budget, major=major))
            continue
        _, hs, used = task
        budget.tick(len(hs)+len(used)+len(goal["nodes"]))
        for h in hs:
            budget.tick(len(h["nodes"]))
        if len(hs) > budget.limits.max_nodes:
            raise ResourceLimitError("case hypothesis limit exceeded")
        local = ContextualDiscovery(context.memory, hs, goal, profile=profile)
        derived = None
        if inferred:
            term, derived = _forward_term(local, budget, split_used=used)
        else:
            term = _forward_term(local, budget)
        if term is not None:
            results.append(term)
            continue
        choice = None
        for i,h in enumerate(hs):
            budget.tick(len(h["nodes"]))
            top = h["nodes"][h["root"]]
            if top["op"] != "or":
                continue
            key = _contract(profile, h)["goal"]
            if key not in used:
                choice = (i, key, subgraph(h, top["left"]), subgraph(h, top["right"]))
                break
        major = None
        if choice is None and derived is not None:
            key, graph, major = derived
            top = graph["nodes"][graph["root"]]
            budget.tick(len(graph["nodes"]))
            choice = (None, key, subgraph(graph, top["left"]), subgraph(graph, top["right"]))
        if choice is None:
            return None
        i, key, left, right = choice
        following = used | {key}
        tasks.extend([("join", hs, i, left, right, major),
                      ("solve", hs+[right], following),
                      ("solve", hs+[left], following)])
    if len(results) != 1:
        raise RuntimeError("case proof stack invariant violated")
    return results[0]


def prove_with_cases(context, records=None, *, limits=None, max_replays=1000,
                     inferred=False):
    """Use existing replay-gated composition with scoped case analysis."""
    return prove_with_records(context, [] if records is None else records,
                              limits=limits, max_replays=max_replays, case_analysis=True,
                              inferred_cases=inferred)
