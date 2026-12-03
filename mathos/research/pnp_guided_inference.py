"""Transitional module alias for canonical pnp_guided_inference."""
import sys
from remetheon.research import pnp_guided_inference as _implementation

sys.modules[__name__] = _implementation
