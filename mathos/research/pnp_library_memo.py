"""Transitional module alias for canonical pnp_library_memo."""
import sys
from remetheon.research import pnp_library_memo as _implementation

sys.modules[__name__] = _implementation
