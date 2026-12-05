"""Transitional import for existing research consumers; implementation lives in remetheon."""
import sys
from remetheon import agents as _implementation
_implementation.MultiAgentMathOS = _implementation.MultiAgentRemetheon

if __name__ == "__main__":
    import runpy
    runpy.run_module("remetheon.agents", run_name="__main__")
else:
    sys.modules[__name__] = _implementation
