"""Transitional import for existing research consumers; implementation lives in remetheon."""
import sys
from remetheon import math_engine as _implementation

if __name__ == "__main__":
    import runpy
    runpy.run_module("remetheon.math_engine", run_name="__main__")
else:
    sys.modules[__name__] = _implementation
