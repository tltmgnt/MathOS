"""Transitional module alias for canonical pnp_adaptive_decision."""
import sys
from remetheon.research import pnp_adaptive_decision as _implementation

sys.modules[__name__] = _implementation
