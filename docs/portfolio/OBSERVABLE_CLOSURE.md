# Finite-dimensional observable closure (R12)

Given a rational polynomial map F and a finite nonempty set of nonzero
seed observables, ObservableClosure constructs a rational polynomial
space by repeatedly adjoining independent residuals of the seed
polynomials and their pullbacks under F. The basis is normalized
by leading coefficients, with exact sparse elimination. Each step
processes one seed or one basis image, retaining its coordinate row.
An insufficient work grant leaves the previous checkpoint unchanged.

When every basis image has been represented, the basis defines H
and the computed action rows define a homogeneous linear map G
with H(F(x))=G(H(x)). The certificate independently checks exact
basis independence, seed reconstruction, all pullback identities and
consistency of the derived map and bridge. The supplied observables
need not separate points; this is not a claim of conjugacy or a
complete description of the original dynamics.

For example the nonlinear shear F(x,y)=(x,y+x^2), with seed y,
closes on H=(y,x^2). Its linear abstraction is G(u,v)=(u+v,v).

```python
from fractions import Fraction
from remetheon.memory.theorem_memory import TheoremMemory
from mathos.research.operator_algebra import _encode
from mathos.research.polynomial_conservation import polynomial_map
from mathos.research.observable_closure import problem, ObservableClosure, verify

F = polynomial_map(2, [
    _encode({(1,0):Fraction(1)}),
    _encode({(0,1):Fraction(1),(2,0):Fraction(1)})
])
p = problem(F, [_encode({(0,1):Fraction(1)})])
m = TheoremMemory("observables.sqlite")
try:
    r = ObservableClosure(m,p)
    for _ in range(3):
        result = r.step(work_cap=10000)
    if result["status"] == "closed":
        print(verify(p,result["certificate"],work_cap=10000))
finally:
    m.close()
```

Restart with the exact same problem and trusted single-writer memory.
The generated bridge and linear system can be used in existing
invariant transport. Optional prove(p,item,memory,work_cap=...,check_cap=...)
checks the nonconstant bridge with native Mathlib proof replay; basis
independence and seed reconstruction remain exact Python checks,
not kernel proofs. Constant-only spaces are valid symbolic closure
certificates but outside the nonconstant bridge proof interface.
No formal refinement of sparse decoding or elimination is claimed.

There is no configured dimension, polynomial degree or lifetime
ceiling. Closure may not occur: F(x)=x^2 and seed x produce
successively higher powers. A finite growing prefix does not prove
nonclosure. Work charges do not bound all bit complexity, memory or
wall time. The operator selects seeds; automatic seed selection,
minimality certification, general nonlinear conjugacy and guaranteed
finite-dimensional abstraction are not claimed.

Tests cover nonlinear shear, dependent seeds, growing spaces, restart,
tampering, allowance denial and optional pinned Mathlib bridge proof.

```sh
python -m unittest discover -s tests -p 'test_observable_closure.py' -v
```

R12 remains partial pending CI verification and acceptance review.
