"""Transitional module alias for canonical pnp_guarded_library_portfolio."""
import sys
from remetheon.research import pnp_guarded_library_portfolio as _implementation

sys.modules[__name__] = _implementation
