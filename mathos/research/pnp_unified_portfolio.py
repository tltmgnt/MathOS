"""Transitional alias for the canonical unified research portfolio."""
import sys
from remetheon.research import pnp_unified_portfolio as _implementation

sys.modules[__name__] = _implementation
