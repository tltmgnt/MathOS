"""Transitional module alias for canonical constraint algebra."""
import sys
from remetheon.research import pnp_constraint_algebra as _implementation

sys.modules[__name__] = _implementation
