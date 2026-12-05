"""Transitional module alias for canonical pnp_library_guard_refinement."""
import sys
from remetheon.research import pnp_library_guard_refinement as _implementation

sys.modules[__name__] = _implementation
