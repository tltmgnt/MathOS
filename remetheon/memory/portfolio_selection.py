"""Finite weighted withdrawal-scenario selection; not theorem evidence."""
from itertools import combinations

from remetheon.memory.theorem_memory import _id
from remetheon.proof_analysis.tga_engine import Budget, Limits, ResourceLimitError


def select_portfolio(supports, scenarios, k, *, strategy="exact", limits=None):
    """Choose at most k stored routes for explicit nonnegative integer weights.

    supports maps root ID to transitive support (including root).
    scenarios maps scenario name to (withdrawal IDs, weight).
    Exact enumeration is fail-closed; greedy is deterministic, not exact.
    The score is modeled coverage, not a probability or proof certificate.
    """
    budget = Budget(Limits() if limits is None else limits)
    if type(k) is not int or k < 0 or strategy not in ("exact", "greedy"):
        raise ValueError("invalid selection policy")
    if type(supports) is not dict or type(scenarios) is not dict:
        raise ValueError("expected support and scenario dictionaries")
    if len(supports) + len(scenarios) > budget.limits.max_nodes:
        raise ResourceLimitError("selection node limit exceeded")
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
            universe.add(rid)
            edges += 1
            if (edges > budget.limits.max_edges or
                    len(universe) > budget.limits.max_nodes):
                raise ResourceLimitError("selection support limit exceeded")
        return out

    normalized, weights, withdrawals = {}, {}, {}
    for root, support in supports.items():
        budget.tick()
        _id(root)
        normalized[root] = ids(support)
        if root not in normalized[root]:
            raise ValueError("support must include root")
    for name, scenario in scenarios.items():
        budget.tick()
        if type(name) is not str or not name:
            raise ValueError("invalid scenario name")
        if type(scenario) not in (tuple, list) or len(scenario) != 2:
            raise ValueError("expected withdrawal IDs and weight")
        removed, weight = scenario
        if type(weight) is not int or weight < 0:
            raise ValueError("expected nonnegative integer weight")
        withdrawals[name], weights[name] = ids(removed), weight
    roots = sorted(normalized)
    names = sorted(weights)
    coverage = {}
    incidence = 0
    for root in roots:
        covered = set()
        for name in names:
            budget.tick(1 + min(len(normalized[root]), len(withdrawals[name])))
            if normalized[root].isdisjoint(withdrawals[name]):
                covered.add(name)
                incidence += 1
                if incidence > budget.limits.max_edges:
                    raise ResourceLimitError("selection incidence limit exceeded")
        coverage[root] = covered

    def value(covered):
        budget.tick(1 + len(covered))
        return sum(weights[n] for n in covered)

    def covered_by(chosen):
        covered = set()
        for root in chosen:
            budget.tick(1 + len(coverage[root]))
            covered.update(coverage[root])
        return covered

    k = min(k, len(roots))
    selected, covered, score = (), set(), 0
    evaluated = 0
    bounds = []
    gains = []
    if strategy == "exact":
        for size in range(k + 1):
            for candidate in combinations(roots, size):
                budget.tick(1 + size)
                evaluated += 1
                current = covered_by(candidate)
                current_score = value(current)
                if current_score > score:
                    selected, covered, score = candidate, current, current_score
    else:
        remaining = list(roots)
        while len(selected) < k:
            best, gain = None, 0
            for root in remaining:
                budget.tick(1 + len(coverage[root]))
                evaluated += 1
                marginal = value(coverage[root] - covered)
                if marginal > gain:
                    best, gain = root, marginal
            # Any optimal k-route set covers at most k times this largest
            # remaining marginal beyond the currently covered scenarios.
            bounds.append(score + k * gain)
            if best is None:
                break
            selected += (best,)
            covered.update(coverage[best])
            score += gain
            gains.append(gain)
            remaining.remove(best)
    upper = value(covered_by(roots))
    if strategy == "greedy":
        upper = min([upper] + bounds)
        # A tighter a posteriori bound using final residual marginals.
        final_gain = 0
        for root in roots:
            budget.tick(1 + len(coverage[root]))
            final_gain = max(final_gain, value(coverage[root] - covered))
        upper = min(upper, score + k * final_gain)
        # Exact rational finite-k guarantee, no floating point or exp.
        budget.tick(k)
        denominator = k ** k if k else 1
        numerator = denominator - (k - 1) ** k if k else 1
        if numerator:
            upper = min(upper, score * denominator // numerator)
        guarantee = {"numerator": numerator, "denominator": denominator}
    else:
        guarantee = {"numerator": 1, "denominator": 1}
    return {"selected": list(selected), "covered_scenarios": sorted(covered),
            "uncovered_scenarios": sorted(set(names) - covered),
            "score": score, "total_weight": sum(weights.values()),
            "upper_bound": score if strategy == "exact" else upper,
            "strategy": strategy, "evaluated": evaluated,
            "marginal_gains": gains, "round_upper_bounds": bounds,
            "guaranteed_fraction": guarantee,
            "absolute_optimality_gap_bound": (0 if strategy == "exact" else upper - score),
            "work_units": budget.work,
            "optimal_for_fixed_model": strategy == "exact" or score == upper,
            "mathematical_certification": "NOT_CERTIFIED"}


def select_checked_portfolio(context, scenarios, k, *, strategy="exact",
                             limits=None, max_replays=1000, max_candidates=32):
    """Freshly replay the existing portfolio, then optimize its supports.

    Replay and selection have separate work limits. No theorem is admitted,
    removed or marked checked by this diagnostic.
    """
    from remetheon.memory.case_research import proof_portfolio

    portfolio = proof_portfolio(context, limits=limits, max_replays=max_replays,
                                max_candidates=max_candidates)
    report = select_portfolio(portfolio["supports"], scenarios, k,
                              strategy=strategy, limits=limits)
    return {**report, "goal": portfolio["goal"],
            "excluded": portfolio["excluded"],
            "portfolio_work_units": portfolio["work_units"]}
