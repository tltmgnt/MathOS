"""Context-local accounting of existing search charges and checker dispatches.

Observation only: this does not authorize or deny proof admission, impose
a budget, or measure Lean inference steps, CPU time or wall clock time.
Nested observers are isolated; all counters restore on exceptional exit.
"""
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass


@dataclass
class DiscoveryCost:
    work: int = 0
    checks: int = 0


_observer = ContextVar("mathos_discovery_cost", default=None)


@contextmanager
def observe_discovery_cost():
    cost = DiscoveryCost()
    token = _observer.set(cost)
    try:
        yield cost
    finally:
        _observer.reset(token)


def charge_work(amount):
    cost = _observer.get()
    if cost is not None:
        cost.work += amount


def charge_check():
    cost = _observer.get()
    if cost is not None:
        cost.checks += 1
