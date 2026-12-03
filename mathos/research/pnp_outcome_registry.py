"""Transitional module alias for the canonical outcome registry."""
import sys
from remetheon.research import pnp_outcome_registry as _implementation

sys.modules[__name__] = _implementation
