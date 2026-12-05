"""Transitional module alias for canonical pnp_semantic_implication."""
import sys
from remetheon.research import pnp_semantic_implication as _implementation

sys.modules[__name__] = _implementation
