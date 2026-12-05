"""Transitional alias for the canonical structural reasoning kernel."""
import sys
from remetheon.research import pnp_structural_kernel as _implementation

sys.modules[__name__] = _implementation
