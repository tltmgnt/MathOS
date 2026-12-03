"""Transitional module alias for canonical pnp_learned_gate."""
import sys
from remetheon.research import pnp_learned_gate as _implementation

sys.modules[__name__] = _implementation
