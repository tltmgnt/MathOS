"""Transitional module alias for canonical pnp_composite_paths."""
import sys
from remetheon.research import pnp_composite_paths as _implementation

sys.modules[__name__] = _implementation
