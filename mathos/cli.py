"""Transitional import for existing research consumers; implementation lives in remetheon."""
import sys
from remetheon import cli as _implementation

if __name__ == "__main__":
    _implementation.main()
else:
    sys.modules[__name__] = _implementation
