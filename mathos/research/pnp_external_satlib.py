"""Transitional module alias for canonical pnp_external_satlib."""
import sys
from remetheon.research import pnp_external_satlib as _implementation

sys.modules[__name__] = _implementation
