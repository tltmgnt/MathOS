"""Transitional alias and CLI for the canonical evidence benchmark."""
import sys
from remetheon.research import pnp_evidence_benchmark as _implementation

if __name__ == "__main__":
    raise SystemExit(_implementation.main())
else:
    sys.modules[__name__] = _implementation
