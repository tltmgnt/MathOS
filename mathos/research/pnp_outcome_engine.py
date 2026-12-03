"""Transitional alias and CLI for the canonical outcome engine."""
import sys
from remetheon.research import pnp_outcome_engine as _implementation

if __name__ == "__main__":
    raise SystemExit(_implementation.main())
else:
    sys.modules[__name__] = _implementation
