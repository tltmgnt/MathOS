"""Least-fixed-point gap planning for finite recursive AND/OR models.

Routes are assumed sufficient, not verified mathematical inferences.
An empty family means no grounded route; a family containing the empty
set means a grounded route needs no additional open leaves.
"""
from .tga_engine import Budget, Limits, ResourceLimitError, ordered, sorted_sets


def analyze_recursive(graph, target, *, limits=None):
    """Exact minimal open-leaf sets, or raise on resource exhaustion.

    Synchronous Kleene iteration starts derived claims at false. Cycles
    cannot bootstrap themselves. No partial result escapes a failed budget.
    """
    budget = Budget(Limits() if limits is None else limits)
    if len(graph) > budget.limits.max_nodes:
        raise ResourceLimitError("TGA node limit exceeded")
    if target not in graph:
        raise ValueError("unknown target")
    edges = 0
    for key, claim in graph.items():
        budget.tick()
        if not isinstance(key, str) or not key:
            raise ValueError("invalid claim ID")
        if claim.state not in {"open", "derived", "established_external"}:
            raise ValueError("unknown claim state")
        if claim.state == "derived":
            if not claim.routes or any(not route for route in claim.routes):
                raise ValueError("derived claims need nonempty routes")
        elif claim.routes:
            raise ValueError("leaf cannot have routes")
        for route in claim.routes:
            for dependency in route:
                budget.tick()
                edges += 1
                if edges > budget.limits.max_edges:
                    raise ResourceLimitError("TGA edge limit exceeded")
                if dependency not in graph:
                    raise ValueError("unknown dependency")
    reachable, stack = set(), [target]
    while stack:
        budget.tick()
        key = stack.pop()
        if key not in reachable:
            reachable.add(key)
            stack.extend(d for r in graph[key].routes for d in r)
    keys = sorted(reachable)
    # A finite Boolean closure for each assignment has at most D productive
    # rounds, where D counts reachable derived vertices. Exact antichains
    # encode the same assignments, so allow one additional equality check.
    # This is an invariant guard, never a partial-result stopping rule.
    productive_round_bound = sum(graph[k].state == "derived" for k in keys)
    stabilization_round_bound = productive_round_bound + 1
    current = {k: ({frozenset({k})} if graph[k].state == "open" else
                   {frozenset()} if graph[k].state == "established_external" else set())
               for k in keys}
    def check_retained(count):
        if count > budget.limits.max_retained_sets:
            raise ResourceLimitError("TGA retained-set limit exceeded")
    retained = sum(map(len, current.values()))
    check_retained(retained)
    rounds = 0
    while True:
        following = {}
        next_retained = 0
        for key in keys:
            budget.tick()
            claim = graph[key]
            if claim.state != "derived":
                following[key] = current[key]
            else:
                frontier = set()
                for route in claim.routes:
                    budget.tick()
                    partial = {frozenset()}
                    for dep in dict.fromkeys(route):
                        budget.tick()
                        joined = set()
                        for left in ordered(partial):
                            for right in ordered(current[dep]):
                                budget.tick()
                                budget.insert(joined, left | right)
                        partial = joined
                        if not partial:
                            break
                    for candidate in ordered(partial):
                        budget.insert(frontier, candidate)
                following[key] = frontier
            next_retained += len(following[key])
            check_retained(retained + next_retained)
        rounds += 1
        if following == current:
            break
        if rounds >= stabilization_round_bound:
            raise RuntimeError("recursive gap stabilization invariant violated")
        current = following
        retained = next_retained
    sets = sorted_sets(current[target])
    return {"target": target, "minimal_completion_sets": sets,
            "status": ("NO_GROUNDED_ROUTE" if not sets else
                       "ROUTE_CLOSED" if sets == [[]] else "BLOCKED"),
            "rounds": rounds, "work_units": budget.work,
            "productive_round_bound": productive_round_bound,
            "stabilization_round_bound": stabilization_round_bound,
            "mathematical_certification": "NOT_CERTIFIED"}
