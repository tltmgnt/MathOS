"""Transitional module alias for canonical pnp_proof_abstraction."""
import sys
from remetheon.research import pnp_proof_abstraction as _implementation

sys.modules[__name__] = _implementation
