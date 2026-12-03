"""Transitional module and CLI alias for canonical pnp_library_ablation."""
import sys
from remetheon.research import pnp_library_ablation as _implementation

if __name__ == "__main__":
    raise SystemExit(_implementation.main())

sys.modules[__name__] = _implementation
