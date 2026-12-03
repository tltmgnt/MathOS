"""Transitional module alias for canonical pnp_library_lemma_macros."""
import sys
from remetheon.research import pnp_library_lemma_macros as _implementation

sys.modules[__name__] = _implementation
