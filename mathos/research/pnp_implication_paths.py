"""Transitional module alias for canonical pnp_implication_paths."""
import sys
from remetheon.research import pnp_implication_paths as _implementation

sys.modules[__name__] = _implementation
