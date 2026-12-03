"""Transitional module and CLI alias for canonical pnp_library_failure_cones_frontier."""
import sys
from remetheon.research import pnp_library_failure_cones_frontier as _implementation

if __name__ == "__main__":
    raise SystemExit(_implementation.main())

sys.modules[__name__] = _implementation
