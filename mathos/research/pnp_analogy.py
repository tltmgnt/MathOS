"""Transitional module alias for canonical pnp_analogy."""
import sys
from remetheon.research import pnp_analogy as _implementation

sys.modules[__name__] = _implementation
