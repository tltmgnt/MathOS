"""Transitional module alias for canonical pnp_guarded_paths."""
import sys
from remetheon.research import pnp_guarded_paths as _implementation

sys.modules[__name__] = _implementation
