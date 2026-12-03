"""Transitional module alias for canonical pnp_budget_scheduler."""
import sys
from remetheon.research import pnp_budget_scheduler as _implementation

sys.modules[__name__] = _implementation
