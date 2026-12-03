"""Transitional module alias for canonical semantic certificate routing."""
import sys
from remetheon.research import pnp_certificate_routes as _implementation

sys.modules[__name__] = _implementation
