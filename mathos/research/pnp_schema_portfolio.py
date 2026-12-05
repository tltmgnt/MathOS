"""Transitional module alias for canonical pnp_schema_portfolio."""
import sys
from remetheon.research import pnp_schema_portfolio as _implementation

sys.modules[__name__] = _implementation
