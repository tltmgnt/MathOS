"""Exact hypothetical residuals of finite modeled completion families.

The caller supplies established leaf IDs for a what-if calculation only.
No theorem memory or proof status is modified or certified.
"""
from .tga_engine import Budget, Limits, ResourceLimitError, sorted_sets


def residual_completions(completion_sets, resolved, *, limits=None):
    """Inclusion-minimal {S \\ resolved : S in completion_sets}.

    Empty family and family containing the empty set stay distinct.
    Valid only while the modeled routes are unchanged; use a fresh replay
    for actual proof acceptance and changed agenda diagnostics.
    """
    budget = Budget(Limits() if limits is None else limits)
    if type(completion_sets) is not list or type(resolved) is not list:
        raise ValueError("expected lists of completion sets and resolved IDs")
    def leaves(values):
        if type(values) is not list:
            raise ValueError("expected a list of leaf IDs")
        result = set()
        for value in values:
            budget.tick()
            if type(value) is not str or not value:
                raise ValueError("leaf IDs must be nonempty strings")
            result.add(value)
        return frozenset(result)
    removed = leaves(resolved)
    frontier = set()
    for completion in completion_sets:
        budget.tick()
        budget.insert(frontier, leaves(completion) - removed)
        if len(frontier) > budget.limits.max_retained_sets:
            raise ResourceLimitError("TGA retained-set limit exceeded")
    return sorted_sets(frontier)
