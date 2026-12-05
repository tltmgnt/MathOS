"""Transitional module alias for canonical pnp_library_admission."""
import sys
from remetheon.research import pnp_library_admission as _implementation

sys.modules[__name__] = _implementation
