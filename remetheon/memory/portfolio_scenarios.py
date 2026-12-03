"""Deterministic support-derived stress scenarios, not probability estimates."""
from itertools import combinations

from remetheon.memory.theorem_memory import _id
from remetheon.memory.portfolio_selection import select_portfolio
from remetheon.proof_analysis.tga_engine import Budget, Limits, ResourceLimitError


def derive_scenarios(supports, *, max_records=12, max_order=2,
                     max_scenarios=100, limits=None):
    """Rank withdrawal records by number of stored routes affected.

    Include the no-withdrawal baseline, then singletons and pairs over a
    bounded highest-impact prefix. All weights are one. Explicitly report
    truncation; never infer likelihood or silently claim exhaustive coverage.
    """
    budget = Budget(Limits() if limits is None else limits)
    if (type(supports) is not dict or type(max_records) is not int
            or max_records < 1 or type(max_scenarios) is not int
            or max_scenarios < 1 or type(max_order) is not int
            or max_order not in (1, 2)):
        raise ValueError("invalid scenario policy")
    if len(supports) > budget.limits.max_nodes:
        raise ResourceLimitError("scenario route limit exceeded")
    incidence, edges = {}, 0
    for root, support in supports.items():
        _id(root)
        if type(support) not in (list, tuple):
            raise ValueError("expected support sequence")
        seen = set()
        for rid in support:
            budget.tick()
            _id(rid)
            edges += 1
            if edges > budget.limits.max_edges:
                raise ResourceLimitError("scenario edge limit exceeded")
            seen.add(rid)
        if root not in seen:
            raise ValueError("support must include root")
        for rid in sorted(seen):
            budget.tick()
            incidence[rid] = incidence.get(rid, 0) + 1
            if len(incidence) > budget.limits.max_nodes:
                raise ResourceLimitError("scenario record limit exceeded")
    ranked = sorted(incidence, key=lambda r: (-incidence[r], r))
    chosen = ranked[:max_records]
    scenarios = {"baseline": ([], 1)}
    candidate_count = 1 + len(chosen)
    if max_order == 2:
        candidate_count += len(chosen) * (len(chosen) - 1) // 2
    for size in range(1, max_order + 1):
        for removed in combinations(chosen, size):
            if len(scenarios) >= max_scenarios:
                break
            budget.tick(1 + size)
            if len(scenarios) >= budget.limits.max_nodes:
                raise ResourceLimitError("scenario count limit exceeded")
            scenarios["withdraw:" + ",".join(removed)] = (list(removed), 1)
        if len(scenarios) >= max_scenarios:
            break
    return {"scenarios": scenarios, "ranked_records": chosen,
            "record_impacts": {r: incidence[r] for r in chosen},
            "records_truncated": len(ranked) > len(chosen),
            "scenarios_truncated": len(scenarios) < candidate_count,
            "work_units": budget.work,
            "weight_policy": "uniform_stress_not_probability"}


def adaptive_checked_selection(context, k, *, max_records=12, max_order=2,
                               max_scenarios=100, limits=None,
                               max_replays=1000, max_candidates=32):
    """Use a single freshly replayed portfolio for generation and selection.

    Each stage has its own work cap; no new admission or withdrawal occurs.
    """
    from remetheon.memory.case_research import proof_portfolio

    portfolio = proof_portfolio(context, limits=limits, max_replays=max_replays,
                                max_candidates=max_candidates)
    model = derive_scenarios(portfolio["supports"], max_records=max_records,
                             max_order=max_order, max_scenarios=max_scenarios,
                             limits=limits)
    selection = select_portfolio(portfolio["supports"], model["scenarios"], k,
                                 strategy="greedy", limits=limits)
    return {"goal": portfolio["goal"], "scenario_model": model,
            "selection": selection, "excluded": portfolio["excluded"],
            "portfolio_work_units": portfolio["work_units"]}
