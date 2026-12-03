"""Transitional module alias for canonical pnp_library_incidence."""
import sys
from remetheon.research import pnp_library_incidence as _implementation

sys.modules[__name__] = _implementation
