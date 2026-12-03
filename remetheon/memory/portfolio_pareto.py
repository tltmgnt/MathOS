"""Exact finite Pareto analysis of stored proof portfolios.

Scenario weights and per-record replay costs are caller-authored model
parameters, not observed failure probabilities or measured kernel time.
"""
from itertools import combinations

from remetheon.memory.theorem_memory import _id
from remetheon.proof_analysis.tga_engine import Budget, Limits, ResourceLimitError


def pareto_portfolios(supports, scenarios, k, *, record_costs=None, limits=None):
    """Retain every nondominated subset of at most k roots, including ties.

    Maximize scenario coverage; minimize modeled replay cost and distinct
    transitive records. Costs are charged once per distinct record (a
    shared-replay model). The empty selection is a valid zero-cost option,
    not a proof. Exact only for the fixed finite input and successful run.
    """
    budget = Budget(Limits() if limits is None else limits)
    if type(k) is not int or k < 0:
        raise ValueError("expected nonnegative portfolio size")
    if type(supports) is not dict or type(scenarios) is not dict:
        raise ValueError("expected support and scenario dictionaries")
    costs = {} if record_costs is None else record_costs
    if type(costs) is not dict:
        raise ValueError("expected record cost dictionary")
    if len(supports) + len(scenarios) + len(costs) > budget.limits.max_nodes:
        raise ResourceLimitError("Pareto input limit exceeded")
    universe, edges = set(), 0

    def ids(values):
        nonlocal edges
        if type(values) not in (list, tuple):
            raise ValueError("expected record ID sequence")
        out = set()
        for rid in values:
            budget.tick()
            _id(rid)
            out.add(rid)
            edges += 1
            if edges > budget.limits.max_edges:
                raise ResourceLimitError("Pareto edge limit exceeded")
        return out

    normalized = {}
    for root, values in supports.items():
        budget.tick()
        _id(root)
        normalized[root] = ids(values)
        if root not in normalized[root]:
            raise ValueError("support must include root")
        universe.update(normalized[root])
        if len(universe) > budget.limits.max_nodes:
            raise ResourceLimitError("Pareto record limit exceeded")
    for rid, cost in costs.items():
        budget.tick()
        _id(rid)
        if rid not in universe or type(cost) is not int or not 1 <= cost <= 2**63-1:
            raise ValueError("expected known record and positive bounded integer cost")
    withdrawals, weights = {}, {}
    for name, scenario in scenarios.items():
        budget.tick()
        if (type(name) is not str or not name or
                type(scenario) not in (tuple, list) or len(scenario) != 2):
            raise ValueError("invalid withdrawal scenario")
        removed, weight = scenario
        if type(weight) is not int or not 0 <= weight <= 2**63-1:
            raise ValueError("expected nonnegative bounded integer weight")
        withdrawals[name], weights[name] = ids(removed), weight
    coverage = {}
    incidence = 0
    for root, support in normalized.items():
        coverage[root] = set()
        for name, removed in withdrawals.items():
            budget.tick(1 + min(len(support), len(removed)))
            if support.isdisjoint(removed):
                coverage[root].add(name)
                incidence += 1
                if incidence > budget.limits.max_edges:
                    raise ResourceLimitError("Pareto coverage limit exceeded")

    def dominates(a, b):
        budget.tick()
        av = (a["coverage"], -a["modeled_replay_cost"], -a["distinct_records"])
        bv = (b["coverage"], -b["modeled_replay_cost"], -b["distinct_records"])
        return all(x >= y for x, y in zip(av, bv)) and av != bv

    frontier, evaluated = [], 0
    roots = sorted(normalized)
    for size in range(min(k, len(roots)) + 1):
        for chosen in combinations(roots, size):
            budget.tick(1 + size)
            evaluated += 1
            covered, support = set(), set()
            for root in chosen:
                budget.tick(len(coverage[root]) + len(normalized[root]))
                covered.update(coverage[root])
                support.update(normalized[root])
            budget.tick(len(covered) + len(support))
            row = {"selected": list(chosen), "coverage": sum(weights[n] for n in covered),
                   "modeled_replay_cost": sum(costs.get(r, 1) for r in support),
                   "distinct_records": len(support), "covered_scenarios": sorted(covered),
                   "support": sorted(support)}
            if any(dominates(old, row) for old in frontier):
                continue
            kept = [old for old in frontier if not dominates(row, old)]
            if len(kept) >= min(budget.limits.max_frontier, budget.limits.max_retained_sets):
                raise ResourceLimitError("Pareto frontier limit exceeded")
            frontier = kept + [row]
    frontier.sort(key=lambda r: (-r["coverage"], r["modeled_replay_cost"],
                                 r["distinct_records"], r["selected"]))
    return {"schema": "mathos.portfolio-pareto/v1", "frontier": frontier,
            "evaluated": evaluated, "work_units": budget.work,
            "exact_for_fixed_model": True, "mathematical_certification": "NOT_CERTIFIED"}


def pareto_checked_portfolios(context, scenarios, k, *, record_costs=None,
                             limits=None, max_replays=1000, max_candidates=32):
    """Freshly replay existing exact routes, then perform read-only selection."""
    from remetheon.memory.case_research import proof_portfolio
    budget = Budget(Limits() if limits is None else limits)
    portfolio = proof_portfolio(context, limits=budget.limits,
                                max_replays=max_replays, max_candidates=max_candidates)
    budget.tick(portfolio["work_units"])
    report = pareto_portfolios(portfolio["supports"], scenarios, k,
                               record_costs=record_costs, limits=budget.limits)
    budget.tick(report["work_units"])
    return {**report, "goal": portfolio["goal"], "excluded": portfolio["excluded"],
            "verified_route_count": len(portfolio["supports"]), "work_units": budget.work}
