"""Context-local accounting of existing search charges and checker dispatches.

Optional scoped limits on existing work charges and checker dispatches.
Neither accounting nor limits authorize mathematical admission, measure
Lean inference steps, or bound all CPU/wall time. Nested observers remain
isolated; active limits are cumulative and restored on exceptional exit.
Single-writer synchronous execution only; do not share scopes with tasks.
"""
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass


@dataclass
class DiscoveryCost:
    work: int = 0
    checks: int = 0


_observer = ContextVar("mathos_discovery_cost", default=None)

_limits = ContextVar("mathos_discovery_limits", default=())


class ScopedAllowance:
    """Read-only public view of a live shared allowance and denial counts."""

    def __init__(self, check_cap, work_cap):
        self._caps = (check_cap, work_cap)
        self._used = [0, 0]
        self._denied = [0, 0]

    def snapshot(self):
        return {"check_cap": self._caps[0], "work_cap": self._caps[1],
                "checker_calls": self._used[0], "charged_work_units": self._used[1],
                "denied_checker_calls": self._denied[0],
                "denied_work_charges": self._denied[1]}


@contextmanager
def limit_discovery_cost(*, check_cap, work_cap):
    """Share one allowance across nested replay, admission and search calls.

    Zero is a valid cap. Every successful charge counts in every active
    scope; if any scope cannot afford it, no scope consumes that charge.
    All active scopes record the denied attempt. A denial raises the
    existing ResourceLimitError before dispatch/charge, never falsity.
    Earlier completed admissions remain durable. Not a database transaction
    or a limit on uninstrumented work/direct checker calls.
    """
    if any(type(x) is not int or x < 0 for x in (check_cap, work_cap)):
        raise ValueError("expected nonnegative integer resource caps")
    allowance = ScopedAllowance(check_cap, work_cap)
    token = _limits.set(_limits.get() + (allowance,))
    try:
        yield allowance
    finally:
        _limits.reset(token)


def _reserve(index, amount):
    scopes = _limits.get()
    if not scopes:
        return
    if type(amount) is not int or amount < 0:
        raise ValueError("invalid discovery resource charge")
    if any(s._used[index] + amount > s._caps[index] for s in scopes):
        for s in scopes:
            s._denied[index] += 1
        # Lazy import avoids a cycle with Budget.tick.
        from remetheon.proof_analysis.tga_engine import ResourceLimitError
        raise ResourceLimitError("shared discovery allowance exhausted")
    for s in scopes:
        s._used[index] += amount



@contextmanager
def observe_discovery_cost():
    cost = DiscoveryCost()
    token = _observer.set(cost)
    try:
        yield cost
    finally:
        _observer.reset(token)


def charge_work(amount):
    _reserve(1, amount)
    cost = _observer.get()
    if cost is not None:
        cost.work += amount


def charge_check():
    _reserve(0, 1)
    cost = _observer.get()
    if cost is not None:
        cost.checks += 1
