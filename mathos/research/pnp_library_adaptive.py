"""Transitional module alias for canonical pnp_library_adaptive."""
import sys
from remetheon.research import pnp_library_adaptive as _implementation

sys.modules[__name__] = _implementation
