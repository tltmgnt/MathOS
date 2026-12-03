"""Transitional module alias for canonical resolution refutation."""
import sys
from remetheon.research import pnp_resolution_refutation as _implementation

sys.modules[__name__] = _implementation
