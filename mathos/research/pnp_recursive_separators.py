"""Transitional module alias for canonical recursive separators."""
import sys
from remetheon.research import pnp_recursive_separators as _implementation

sys.modules[__name__] = _implementation
