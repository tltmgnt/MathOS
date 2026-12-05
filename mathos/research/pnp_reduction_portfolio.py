"""Transitional module alias for canonical reduction portfolio."""
import sys
from remetheon.research import pnp_reduction_portfolio as _implementation

sys.modules[__name__] = _implementation
