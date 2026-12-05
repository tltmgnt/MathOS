"""Transitional module alias for canonical pnp_external_satlib_reference."""
import sys
from remetheon.research import pnp_external_satlib_reference as _implementation

sys.modules[__name__] = _implementation
