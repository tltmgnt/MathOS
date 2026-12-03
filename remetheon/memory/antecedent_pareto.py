"""Finite Pareto layers for optimistic antecedent-search proposals.

These are planning metrics, not proof evidence or measured replay cost.
"""
from remetheon.memory.theorem_memory import _id
from remetheon.proof_analysis.tga_engine import Budget, Limits, ResourceLimitError


def antecedent_layers(proposals, *, limits=None):
    """Order candidates by nondomination, retaining all objective ties.

    Each row has an exact antecedent ID, an optimistic count of avoided
    minimum cuts, the checked source support size and antecedent graph
    size. Maximize avoided cuts; minimize the other two metrics.
    Return every layer or fail closed; never return a partial ranking.
    """
    budget = Budget(Limits() if limits is None else limits)
    if type(proposals) is not list:
        raise ValueError("expected proposal list")
    if len(proposals) > budget.limits.max_nodes:
        raise ResourceLimitError("antecedent proposal limit exceeded")
    rows = {}
    for row in proposals:
        budget.tick()
        if type(row) is not dict or set(row) != {
                "goal", "avoided", "support_size", "graph_size"}:
            raise ValueError("invalid antecedent proposal")
        goal = row["goal"]
        _id(goal)
        if goal in rows or any(type(row[k]) is not int or row[k] < 1
                               for k in ("avoided", "support_size", "graph_size")):
            raise ValueError("duplicate or invalid antecedent proposal")
        rows[goal] = (row["avoided"], -row["support_size"], -row["graph_size"])
    # Pairwise strict dominance is a finite acyclic relation. Topological
    # peeling gives all successive nondominated fronts.
    outgoing = {g: [] for g in rows}
    incoming = dict.fromkeys(rows, 0)
    edges = 0
    goals = sorted(rows)
    for i, a in enumerate(goals):
        for b in goals[i+1:]:
            budget.tick()
            x, y = rows[a], rows[b]
            if x == y:
                continue
            if all(p >= q for p, q in zip(x, y)):
                left, right = a, b
            elif all(p <= q for p, q in zip(x, y)):
                left, right = b, a
            else:
                continue
            edges += 1
            if edges > budget.limits.max_edges:
                raise ResourceLimitError("antecedent dominance edge limit exceeded")
            outgoing[left].append(right)
            incoming[right] += 1
    layers = []
    ready = [g for g in goals if not incoming[g]]
    while ready:
        if len(ready) > budget.limits.max_frontier:
            raise ResourceLimitError("antecedent frontier limit exceeded")
        layer = sorted(ready, key=lambda g: tuple(-v for v in rows[g]) + (g,))
        layers.append(layer)
        ready = []
        for g in layer:
            budget.tick()
            for other in outgoing[g]:
                budget.tick()
                incoming[other] -= 1
                if not incoming[other]:
                    ready.append(other)
    return {"layers": layers, "work_units": budget.work,
            "mathematical_certification": "NOT_CERTIFIED"}
