"""Transitional module alias for canonical pnp_signed_horn."""
import sys
from remetheon.research import pnp_signed_horn as _implementation

sys.modules[__name__] = _implementation
