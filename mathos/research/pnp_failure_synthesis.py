"""Transitional alias and CLI for the canonical failure synthesis engine."""
import sys
from remetheon.research import pnp_failure_synthesis as _implementation

if __name__ == "__main__":
    raise SystemExit(_implementation.main())
else:
    sys.modules[__name__] = _implementation
