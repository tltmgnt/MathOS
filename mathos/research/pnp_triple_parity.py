"""Transitional module alias for canonical triple parity certificates."""
import sys
from remetheon.research import pnp_triple_parity as _implementation

sys.modules[__name__] = _implementation
