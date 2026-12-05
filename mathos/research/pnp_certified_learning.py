"""Transitional module alias for canonical pnp_certified_learning."""
import sys
from remetheon.research import pnp_certified_learning as _implementation

sys.modules[__name__] = _implementation
