# Automatic polynomial bridge discovery (R12)

BridgeResearch searches for nonconstant rational polynomial maps H
satisfying H(F(x)) = G(H(x)), given a rational polynomial target
F: Q^n -> Q^n and a homogeneous linear source G: Q^m -> Q^m.
The source is supplied, not invented. Its zero map is allowed.
The target can be nonlinear, and n and m need not agree.
The new algorithm does not require a supplied bridge.

Write H as a vector of unknown polynomial coefficients. Since G
is homogeneous linear, H(F)-G(H) depends linearly on these
coefficients. Enumerate each coordinate unit vector times each
monomial, including constants, in graded lexicographic order,
with the coordinate index changing fastest. Exact sparse column
elimination yields a nonzero relation whenever a new column is
dependent on the independent columns retained so far. Constant-only
relations are not emitted; nonconstant relations are normalized
to primitive integer coefficients. These are candidate maps, not
necessarily injective, surjective, invertible or dynamically complete.

```python
from fractions import Fraction
from remetheon.memory.theorem_memory import TheoremMemory
from mathos.research.operator_algebra import _encode
from mathos.research.polynomial_conservation import polynomial_map, candidate
from mathos.research.polynomial_bridge_discovery import BridgeResearch, verify
from mathos.research.invariant_transport import transport

F = polynomial_map(1, [_encode({(0,): Fraction(2), (1,): Fraction(-1)})])
G = polynomial_map(1, [_encode({(1,): Fraction(-1)})])
m = TheoremMemory("bridges.sqlite")
try:
    r = BridgeResearch(m, F, G)
    for _ in range(2):
        print(r.step(work_cap=100000))
    for item in r.candidates():
        print(verify(F, G, item, work_cap=100000))
        P = candidate(G, _encode({(2,): Fraction(1)}))
        print(transport(F, G, item["bridge"], P))
finally:
    m.close()
```

The reflection F(x)=2-x yields H(x)=x-1 and the existing
transport engine obtains the nonconstant invariant x^2-2x.
The exact checker binds both systems and the bridge, redoes all
coordinate substitutions and rejects false or constant-only maps.
The optional prove function generates exact unexpanded rational ring
goals for every coordinate, with a native dependency-bound conjunction
and fresh replay. It does not formally verify the decoder or elimination
algorithm. The resulting certificate may be supplied to the existing
invariant transport and agenda interfaces; automatic agenda ingestion
is not part of this cycle.

Each completed column and emitted candidate commit atomically.
Insufficient work leaves the earlier checkpoint intact. Restart using
the same systems and a trusted single-writer theorem memory. Historical
candidate rows require fresh verification. There is no configured
mathematical degree or lifetime ceiling, but each step needs enough
resources. No guaranteed termination, complete basis certification,
absence-of-bridge decision, nonlinear-source solver, or memory/bit
complexity bound is claimed. Higher-degree and large-dimensional
searches can be expensive. A finite prefix with no candidate is not a
proof that no bridge exists.

Run the affine, nonlinear, vector, tamper, restart, allowance and
optional pinned Mathlib controls with:

```sh
python -m unittest discover -s tests -p 'test_polynomial_bridge_discovery.py' -v
```

R12 remains partial pending actual verification and acceptance review.
