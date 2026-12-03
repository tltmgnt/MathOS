"""Transitional module alias for canonical compositional search."""
import sys
from remetheon.research import pnp_compositional as _implementation

sys.modules[__name__] = _implementation
