# Ω-107 — native dynamics arithmetic regression

Selected parent: PR #690, 9b191cdb5175a64c4c4a417760a9e9790458c9ad.
All 12 observed parent workflows were queued. Focused proof replay
46724591848 had no artifacts. Full local git ls-remote failed DNS
resolution. No native full-module or kernel CI result observed.

Eight tests cross-check native sparse elimination and derivative
advancement against the separate developer polynomial oracle. Cases:
graded monomial enumeration in dimensions 1–4, reflection/shear
invariant 2x+y, nonlinear shear invariant x, rational oscillator
invariant 4x²+y², second-order oscillator relation D²+1, nonlinear
energy relation D+2, nilpotent derivative relation D³, and an
eight-column growing derivative prefix with no discovered relation.
Every discovered invariant in the three bounded invariant searches
is checked using the separate arithmetic path.

## Actual isolated execution

Python 3.13.5: eight tests passed, zero skips or failures. The test
file's locally computed Git blob hash is
69b9714f2a5c0a697645729b87e2c33bd5b0a470, matching the committed blob.
The local harness used manually extracted native and oracle functions
from five files at the selected parent SHA, with minimal imports and
a no-op charge_work shim. The 26 function snippets matched the
connector-fetched source in character count and FNV-1a 32-bit
checksum (noncryptographic comparison). This is isolated arithmetic
execution, not a full repository checkout or a resource accounting,
persistence, public API, discovery scheduling, or kernel test.
No mathematical source functions were modified in this cycle.

The integrated CI workflow registers the identical test file against
the complete repository modules; execution pending. No strict
acceptance promotion, external evaluation, merge or main mutation.
