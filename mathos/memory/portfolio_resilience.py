"""Finite weighted withdrawal diagnostics for replayed proof portfolios.

Weights are positive integer intervention costs chosen by the caller,
not measured failure probabilities. Protected records are excluded from
the modeled withdrawal universe, not exempted from kernel replay.
"""
from mathos.memory.case_research import proof_portfolio, withdrawal_cutsets
from mathos.memory.theorem_memory import _id
from mathos.proof_analysis.tga_engine import Budget, Limits, ResourceLimitError


def weighted_cutsets(supports, *, costs=None, protected=None, limits=None):
    """Exact cheapest feasible hitting sets, or no feasible withdrawal.

    Every support includes its proof root. A missing portfolio has cost
    zero to disable; a support consisting entirely of protected records
    cannot be disabled in this model. Positive costs ensure every minimum
    is inclusion-minimal. Missing costs default to one; unknown IDs fail.
    This is not a mathematical refutation or a probabilistic risk model.
    """
    budget = Budget(Limits() if limits is None else limits)
    costs = {} if costs is None else costs
    protected = [] if protected is None else protected
    if type(supports) is not list or type(costs) is not dict or type(protected) is not list:
        raise ValueError("invalid weighted withdrawal inputs")
    if max(len(supports), len(costs), len(protected)) > budget.limits.max_nodes:
        raise ResourceLimitError("weighted input count limit exceeded")
    universe, rows, edges = set(), [], 0
    for support in supports:
        if type(support) is not list or not support:
            raise ValueError("expected nonempty proof support")
        row = set()
        for rid in support:
            budget.tick()
            _id(rid)
            row.add(rid)
            universe.add(rid)
            edges += 1
            if len(universe) > budget.limits.max_nodes or edges > budget.limits.max_edges:
                raise ResourceLimitError("weighted support limit exceeded")
        rows.append(row)
    for rid, cost in costs.items():
        budget.tick()
        _id(rid)
        if rid not in universe or type(cost) is not int or not 1 <= cost <= 2**63-1:
            raise ValueError("expected known record and positive bounded integer cost")
    for rid in protected:
        budget.tick()
        _id(rid)
        if rid not in universe:
            raise ValueError("unknown protected record")
    excluded = set(protected)
    eligible = []
    for row in rows:
        budget.tick(len(row))
        eligible.append(sorted(row - excluded))
    best, winners = None, []
    if not any(not row for row in eligible):
        # Enumerate minimal feasible cuts with the existing exact solver.
        # Sum modeled work before returning; never publish partial optima.
        cuts = withdrawal_cutsets(eligible, limits=budget.limits)
        budget.tick(cuts["work_units"])
        for cut in cuts["minimal_withdrawal_sets"]:
            budget.tick(1 + len(cut))
            cost = sum(costs.get(rid, 1) for rid in cut)
            if best is None or cost < best:
                best, winners = cost, [cut]
            elif cost == best:
                winners.append(cut)
    return {"schema": "mathos.weighted-withdrawal/v1",
            "minimum_withdrawal_cost": best,
            "minimum_cost_withdrawal_sets": winners,
            "withdrawal_feasible": best is not None,
            "protected_records": sorted(excluded),
            "record_costs": {rid: costs.get(rid, 1) for rid in sorted(universe)},
            "work_units": budget.work,
            "mathematical_certification": "NOT_CERTIFIED"}


def weighted_proof_portfolio(context, *, costs=None, protected=None, limits=None,
                             max_replays=1000, max_candidates=32):
    """Freshly replay an exact portfolio, then analyze its finite supports.

    No records are changed. The two modeled phases share a checked work
    allowance at return, not an interruptible kernel or wall-clock cap.
    An empty proof portfolio is not a resilient mathematical result.
    """
    budget = Budget(Limits() if limits is None else limits)
    portfolio = proof_portfolio(context, limits=budget.limits,
                                max_replays=max_replays, max_candidates=max_candidates)
    budget.tick(portfolio["work_units"])
    weighted = weighted_cutsets(list(portfolio["supports"].values()), costs=costs,
                                protected=protected, limits=budget.limits)
    budget.tick(weighted["work_units"])
    return {**weighted, "goal": portfolio["goal"], "portfolio": portfolio,
            "verified_route_count": len(portfolio["supports"]),
            "work_units": budget.work}
