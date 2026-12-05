"""Transitional module alias for canonical pnp_proof_library."""
import sys
from remetheon.research import pnp_proof_library as _implementation

sys.modules[__name__] = _implementation
