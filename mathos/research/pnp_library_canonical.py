"""Transitional module alias for canonical pnp_library_canonical."""
import sys
from remetheon.research import pnp_library_canonical as _implementation

sys.modules[__name__] = _implementation
