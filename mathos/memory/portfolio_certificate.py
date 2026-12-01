"""Independent arithmetic check of a deterministic greedy selection report.

This verifier consumes modeled supports, not mathematical proof evidence.
It does not invoke the optimizer, enumerate subsets, or admit any theorem.
"""
from mathos.memory.theorem_memory import _id
from mathos.proof_analysis.tga_engine import Budget, Limits, ResourceLimitError


def verify_greedy_report(supports, scenarios, k, report, *, limits=None):
    """Recompute greedy choices, marginal caps, objective and rational bound.

    Return a fresh validated summary; raise on mismatch or resource exhaustion.
    Only the reported deterministic greedy trace is checked, not timing or
    work counters from the producer. No claim of Lean/Python refinement.
    """
    budget = Budget(Limits() if limits is None else limits)
    if (type(k) is not int or k < 0 or type(report) is not dict
            or type(supports) is not dict or type(scenarios) is not dict):
        raise ValueError("invalid certificate input")
    if len(supports) + len(scenarios) > budget.limits.max_nodes:
        raise ResourceLimitError("certificate node limit exceeded")
    seen_ids, edge_count = set(), 0

    def normalize(values):
        nonlocal edge_count
        if type(values) not in (tuple, list):
            raise ValueError("expected record ID sequence")
        result = set()
        for record in values:
            budget.tick()
            _id(record)
            result.add(record)
            seen_ids.add(record)
            edge_count += 1
            if (edge_count > budget.limits.max_edges or
                    len(seen_ids) > budget.limits.max_nodes):
                raise ResourceLimitError("certificate incidence limit exceeded")
        return result

    route_sets = {}
    for root, support in supports.items():
        budget.tick()
        _id(root)
        route_sets[root] = normalize(support)
        if root not in route_sets[root]:
            raise ValueError("support omits root")
    withdrawals, weights = {}, {}
    for name, row in scenarios.items():
        budget.tick()
        if (type(name) is not str or not name or type(row) not in (tuple, list)
                or len(row) != 2 or type(row[1]) is not int or row[1] < 0):
            raise ValueError("invalid scenario")
        withdrawals[name], weights[name] = normalize(row[0]), row[1]

    roots = sorted(route_sets)
    k = min(k, len(roots))
    selected = report.get("selected")
    if (report.get("strategy") != "greedy" or type(selected) is not list
            or len(selected) > k or any(type(r) is not str for r in selected)):
        raise ValueError("invalid greedy trace")
    remaining = set(roots)
    uncovered = set(weights)
    score, gains, round_caps = 0, [], []
    # Recompute from the withdrawal sets at each prefix, without trusting
    # the optimizer's precomputed coverage matrix or claimed gains.
    def residual(root):
        hits = set()
        for name in sorted(uncovered):
            budget.tick(1 + min(len(route_sets[root]), len(withdrawals[name])))
            if not route_sets[root].intersection(withdrawals[name]):
                hits.add(name)
        return hits

    def best_choice():
        best, gain, hits = None, 0, set()
        for root in sorted(remaining):
            current = residual(root)
            budget.tick(1 + len(current))
            marginal = sum(weights[n] for n in current)
            if marginal > gain:
                best, gain, hits = root, marginal, current
        return best, gain, hits

    for root in selected:
        best, gain, hits = best_choice()
        round_caps.append(score + k * gain)
        if best is None or root != best:
            raise ValueError("non-greedy or repeated proof selection")
        remaining.remove(root)
        uncovered.difference_update(hits)
        gains.append(gain)
        score += gain
    _, final_gain, _ = best_choice()
    if len(selected) < k:
        if final_gain:
            raise ValueError("premature positive-gain termination")
        round_caps.append(score)
    # Recompute full portfolio coverage from the final uncovered scenarios.
    attainable = set()
    for root in roots:
        attainable.update(residual(root))
    budget.tick(1 + len(attainable))
    full_cap = score + sum(weights[n] for n in attainable)
    budget.tick(k)
    denominator = k ** k if k else 1
    numerator = denominator - (k - 1) ** k if k else 1
    upper = min([full_cap, score + k * final_gain,
                 score * denominator // numerator] + round_caps)
    expected = {"score": score, "marginal_gains": gains,
                "round_upper_bounds": round_caps, "upper_bound": upper,
                "guaranteed_fraction": {"numerator": numerator,
                                        "denominator": denominator},
                "absolute_optimality_gap_bound": upper - score,
                "covered_scenarios": sorted(set(weights) - uncovered),
                "uncovered_scenarios": sorted(uncovered),
                "total_weight": sum(weights.values()),
                "optimal_for_fixed_model": score == upper}
    for name, value in expected.items():
        if report.get(name) != value:
            raise ValueError("greedy report mismatch: " + name)
    return {**expected, "selected": list(selected),
            "status": "MODELED_TRACE_CHECKED",
            "work_units": budget.work,
            "mathematical_certification": "NOT_CERTIFIED"}
