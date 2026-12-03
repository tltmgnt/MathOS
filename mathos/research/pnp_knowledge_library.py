"""Transitional module alias for canonical pnp_knowledge_library."""
import sys
from remetheon.research import pnp_knowledge_library as _implementation

sys.modules[__name__] = _implementation
