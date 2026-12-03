"""Transitional module alias for canonical pnp_library_failure_cones."""
import sys
from remetheon.research import pnp_library_failure_cones as _implementation

sys.modules[__name__] = _implementation
