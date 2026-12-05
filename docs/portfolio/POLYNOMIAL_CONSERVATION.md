# Polynomial conservation discovery (R12)

For a rational polynomial map F: Q^n -> Q^n, discover nonconstant
polynomials P satisfying the exact identity P(F(x)) = P(x).
The discrete first integral is preserved under each iteration of F.
This does not establish stability, convergence, continuous-time
invariance or any general global regularity theorem.

The problem is a data-only rational-polynomial-map/v1 object with a
positive dimension and exactly one sparse polynomial per output
coordinate. Sparse terms use the existing operator-algebra canonical
encoding [exponent vector, signed numerator hex, denominator hex].
Construct inputs with the existing _encode helper, e.g.:

```python
from fractions import Fraction
from mathos.research.operator_algebra import _encode
from mathos.research.polynomial_conservation import (
    polynomial_map, ConservationResearch, verify, prove
)
from remetheon.memory.theorem_memory import TheoremMemory

F = polynomial_map(2, [
    _encode({(0,1):Fraction(-1)}),
    _encode({(1,0):Fraction(1)})
])
m = TheoremMemory("conservation.sqlite")
try:
    r = ConservationResearch(m,F)
    for _ in range(5):
        print(r.step(work_cap=100000))
    for c in r.candidates():
        print(verify(F,c,work_cap=100000))
finally:
    m.close()
```

The rotation (x,y) -> (-y,x) admits x^2+y^2. For each nonconstant
monomial m the algorithm computes D(m)=m(F)-m and performs exact
incremental elimination on these sparse polynomial images. A linear
dependence supplies a candidate invariant. Constants are deliberately
omitted since every constant is conserved. Each candidate is
independently checked by direct substitution and exact rational
coefficient comparison, rather than accepting elimination metadata.
The cursor enumerates weak compositions in graded lex order, with
no configured degree or lifetime ceiling. Each completed monomial
and its candidate are committed together. An insufficient work grant
leaves the preceding checkpoint intact. Restart with the same map.

Search is opt-in and single trusted writer. The checkpoint digest
detects accidental changes, not malicious wholesale database rewriting.
The elimination table grows, each step can be expensive, and the
search can continue indefinitely even when no nonconstant invariant
exists. A finite prefix does not establish absence of other invariants.
The implementation does not certify a complete generating set of the
invariant algebra or a degree bound. Work charges are not a complete
bit-complexity, memory or wall-clock limit.

Optional prove(memory,F,c,work_cap=...,check_cap=...) regenerates the
unexpanded rational composition equality over all rational inputs and
uses the existing pinned Mathlib rational_ring strategy and fresh native
theorem replay. The translation is not a formally refined decoder.
Historical candidate rows are not proof evidence. No mathematical
credit is assigned to a failed or unavailable Lean replay.

Tests cover rotational energy, a nonlinear shear (x,y)->(x,y+x^2),
translation with no candidate in the tested prefix, cursor order,
restart, insufficient grants, tampered certificates and optional
pinned Mathlib replay. These are visible developer controls, not
independent evaluation. Run:

```sh
python -m unittest discover -s tests -p 'test_polynomial_conservation.py' -v
```

R12 remains partial pending actual verification and further invariant
and proof-pattern coverage.
