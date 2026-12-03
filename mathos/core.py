"""Transitional import for existing research consumers; implementation lives in remetheon."""
import sys
from remetheon import core as _implementation
_implementation.MathOS = _implementation.Remetheon

if __name__ == "__main__":
    import runpy
    runpy.run_module("remetheon.core", run_name="__main__")
else:
    sys.modules[__name__] = _implementation
