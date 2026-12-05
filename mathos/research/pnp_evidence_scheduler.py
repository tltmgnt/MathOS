"""Transitional alias and CLI for the canonical evidence scheduler."""
import sys
from remetheon.research import pnp_evidence_scheduler as _implementation

if __name__ == "__main__":
    raise SystemExit(_implementation.main())
else:
    sys.modules[__name__] = _implementation
