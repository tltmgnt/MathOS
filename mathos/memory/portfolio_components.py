"""Exact finite optimization by separable positive-weight scenario components.

This partitions route/scenario incidence, not mathematical proof theories.
A baseline scenario covering all routes generally prevents decomposition.
"""
from itertools import combinations

from mathos.proof_analysis.tga_engine import Budget, Limits, ResourceLimitError


def _normalize(model, budget):
    if type(model) is not dict:
        raise ValueError("invalid finite model")
    routes, rows = model.get("routes"), model.get("scenarios")
    if type(routes) is not list or type(rows) is not list:
        raise ValueError("invalid model lists")
    if len(routes) + len(rows) > budget.limits.max_nodes:
        raise ResourceLimitError("component node limit exceeded")
    allowed = set()
    for r in routes:
        budget.tick()
        if type(r) is not int or r < 0 or r in allowed:
            raise ValueError("invalid or duplicate route ID")
        allowed.add(r)
    positive, edges = [], 0
    for row in rows:
        budget.tick()
        if (type(row) is not dict or type(row.get("weight")) is not int
                or row["weight"] < 0 or type(row.get("live")) is not list):
            raise ValueError("invalid weighted scenario")
        live = set()
        for r in row["live"]:
            budget.tick()
            edges += 1
            if edges > budget.limits.max_edges:
                raise ResourceLimitError("component edge limit exceeded")
            if type(r) is not int or r not in allowed:
                raise ValueError("scenario references unknown route")
            live.add(r)
        if row["weight"] and live:
            positive.append((live, row["weight"]))
    return sorted(allowed), positive


def _check_partition(routes, rows, groups, budget):
    if type(groups) is not list:
        raise ValueError("invalid component partition")
    allowed, owner = set(routes), {}
    if len(groups) > len(routes):
        raise ValueError("too many components")
    for i, group in enumerate(groups):
        if type(group) is not list or not group:
            raise ValueError("empty or malformed component")
        for r in group:
            budget.tick()
            if type(r) is not int or r not in allowed or r in owner:
                raise ValueError("invalid overlapping component")
            owner[r] = i
    if set(owner) != allowed:
        raise ValueError("incomplete route partition")
    local = [[] for _ in groups]
    for live, weight in rows:
        budget.tick(1 + len(live))
        owners = {owner[r] for r in live}
        if len(owners) != 1:
            raise ValueError("positive scenario crosses components")
        local[next(iter(owners))].append((live, weight))
    return local


def _discover(routes, rows, budget):
    parent = {r: r for r in routes}
    size = {r: 1 for r in routes}

    def find(r):
        while parent[r] != r:
            budget.tick()
            parent[r] = parent[parent[r]]
            r = parent[r]
        return r

    for live, _ in rows:
        a = min(live)
        for r in sorted(live):
            budget.tick()
            x, y = find(a), find(r)
            if x != y:
                if size[x] < size[y]:
                    x, y = y, x
                parent[y] = x
                size[x] += size[y]
    groups = {}
    for r in routes:
        budget.tick()
        groups.setdefault(find(r), []).append(r)
    return sorted(groups.values())


def component_optimum(model, k, *, components=None, limits=None):
    """Return exact modeled optimum or raise, never an incomplete exact score.

    For each component enumerate subsets once, retain best at-most-capacity
    witnesses, then allocate capacity with max-plus dynamic programming.
    All stages share one instrumented Budget; sorting, integer bit costs and
    interpreter overhead are not fully metered. No Lean invocation.
    """
    if type(k) is not int or k < 0:
        raise ValueError("invalid capacity")
    budget = Budget(Limits() if limits is None else limits)
    routes, rows = _normalize(model, budget)
    k = min(k, len(routes))
    groups = _discover(routes, rows, budget) if components is None else components
    local = _check_partition(routes, rows, groups, budget)
    groups = [sorted(g) for g in groups]
    if (len(groups) + 1) * (k + 1) > budget.limits.max_retained_sets:
        raise ResourceLimitError("capacity table limit exceeded")
    if k + 1 > budget.limits.max_frontier:
        raise ResourceLimitError("capacity frontier limit exceeded")

    tables = []
    evaluated = 0
    for group, scenarios in zip(groups, local):
        cap = min(k, len(group))
        best = [(0, ()) for _ in range(cap + 1)]
        for count in range(cap + 1):
            for subset in combinations(group, count):
                budget.tick(1 + count)
                evaluated += 1
                chosen = set(subset)
                score = 0
                for live, weight in scenarios:
                    budget.tick(1 + min(len(live), len(chosen)))
                    if live.intersection(chosen):
                        score += weight
                if score > best[count][0]:
                    best[count] = (score, subset)
        for count in range(1, cap + 1):
            budget.tick()
            if best[count - 1][0] >= best[count][0]:
                best[count] = best[count - 1]
        tables.append(best)

    # Each DP entry stores a score and selected local capacities. Recover
    # witnesses from the local tables; no global subset enumeration.
    dp = [(0, ()) for _ in range(k + 1)]
    transitions = 0
    for table in tables:
        next_dp = []
        for capacity in range(k + 1):
            winner = None
            for a in range(min(capacity, len(table) - 1) + 1):
                budget.tick(1 + len(dp[capacity - a][1]))
                transitions += 1
                prior, allocation = dp[capacity - a]
                score = prior + table[a][0]
                if winner is None or score > winner[0]:
                    winner = (score, allocation + (a,))
            next_dp.append(winner)
        dp = next_dp
    score, allocation = dp[k]
    selected = sorted(r for table, a in zip(tables, allocation) for r in table[a][1])
    # Recompute global coverage directly before returning the witness.
    chosen = set(selected)
    actual = 0
    for live, weight in rows:
        budget.tick(1 + min(len(chosen), len(live)))
        if chosen.intersection(live):
            actual += weight
    if len(selected) > k or actual != score:
        raise ValueError("component recombination mismatch")
    return {"score": score, "selected": selected, "components": groups,
            "allocation": list(allocation),
            "local_value_tables": [[v for v, _ in t] for t in tables],
            "local_subsets_evaluated": evaluated, "dp_transitions": transitions,
            "work_units": budget.work, "optimal_for_fixed_model": True,
            "mathematical_certification": "NOT_CERTIFIED"}
