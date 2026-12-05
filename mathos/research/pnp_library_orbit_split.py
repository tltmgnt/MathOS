"""Transitional module alias for canonical pnp_library_orbit_split."""
import sys
from remetheon.research import pnp_library_orbit_split as _implementation

sys.modules[__name__] = _implementation
