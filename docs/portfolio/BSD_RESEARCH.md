# Birch and Swinnerton-Dyer: exact arithmetic geometry research

This specialized domain engine works with nonsingular integral short
Weierstrass models E: y² = x³ + ax + b over Q. It computes rational point
addition, doubling and scalar multiplication, discriminant and j-invariant,
good-prime Frobenius traces, local Euler factors, multiplicative
Dirichlet coefficients and nontorsion witnesses. No fixed application-level
prime, scalar or local exponent ceiling is imposed.

## Example

```python
from mathos.research.bsd_engine import (
    curve, multiply, local_factor, verify_local, coefficients,
    verify_coefficients, nontorsion_certificate, verify_nontorsion,
)

E = curve(0, -2)
P = (3, 5)
print(multiply(E, 2, P))  # (129/100, -383/1000)

f = local_factor(E, 7)
assert verify_local(E, 7, f)
assert f["points"] == 7 and f["trace"] == 1

a = coefficients(E, [[5, 4], [7, 2]])
assert verify_coefficients(E, [[5, 4], [7, 2]], a)

w = nontorsion_certificate(E, P, [5, 7, 11])
assert verify_nontorsion(E, P, [5, 7, 11], w)
assert w["status"] == "nontorsion"
```

Points use exact rational coordinates or None for the identity at infinity.
Scalar witnesses record each double-and-add stage. Rational certificate
coordinates are canonical hexadecimal numerator/denominator pairs.
The checker replays the arithmetic; its scalar operations share the
producer implementation.

## Mathematical contracts

The short model invariants are Δ = -16(4a³+27b²), c4 = -48a,
c6 = -864b and j = c4³/Δ. Singular models are rejected.

For a prime p >= 5 not dividing this model's discriminant, the local
certificate counts all affine fibers and adds the point at infinity.
The producer tabulates square residues; the verifier independently
uses Euler's criterion, checking each fiber and the exact count.
The Frobenius trace is a_p = p+1-#E(F_p), and the local denominator
is 1-a_p T+p T². The Hasse bound a_p² <= 4p is checked.
The engine intentionally rejects p=2,3 and model-bad primes; it
does not minimize models or classify bad reduction.

The good-prime-power coefficient sequence starts at A_0=1, A_1=a_p
and satisfies A_k=a_p A_(k-1)-p A_(k-2). Coefficients multiply across
distinct prime powers. These are finite coefficients of the good
Euler factors, not an evaluation of the complete L-function.

## Certified nontorsion and algebraic rank lower witness

Use the standard good-reduction theorem that prime-to-p rational
torsion injects into E(F_p). For any prime ell, the ell-primary torsion
order must divide every local group order with p != ell. Given at
least two distinct good primes, a conservative bound divisible by the
torsion order is the lcm of all gcds obtained by omitting one local
order at a time. This may be looser than the sharp prime-primary bound
but does not incorrectly assume full torsion injection at p.

If B is this bound and [B]P is not infinity, P is nontorsion. Under
the stated reduction theorem and Mordell-Weil theorem, the rational
rank is at least one. If [B]P is infinity, this API reports
inconclusive rather than inferring rank zero. The example uses
local orders 6, 7, 12 and B=6. It demonstrates a rank lower witness
for a known curve, not a new BSD theorem. The reduction theorem and
rank argument are documented mathematical dependencies, not newly
formalized by the Python checker.

## Formal verification and limits

formal/ArithmeticGeometry.lean checks the short-model discriminant,
c4, c6 and affine equation against the pinned Mathlib definitions, and
replays associativity and inverse laws for the actual Mathlib
nonsingular rational-point group. These are existing algebraic facts.
The finite field counting, rational implementation refinement,
torsion reduction and Mordell-Weil conclusions are not yet proven
end-to-end in Lean.

```sh
python -m unittest discover -s tests -p 'test_bsd_engine.py' -v
# In the pinned Mathlib checkout:
lake env lean /path/to/MathOS/formal/ArithmeticGeometry.lean
```

Tests cover rational group arithmetic, 24 small prime/curve counts
against exhaustive independent enumeration, prime 1009, exponent
200, a large scalar on a torsion point, nontorsion witnesses and
tampering. CI execution must be confirmed.

Point counting uses O(p) storage and field operations before primality
and arithmetic costs; naive prime verification and rational coefficient
growth remain practical constraints. There is no general L-function
evaluation, analytic continuation, certified analytic rank, regulator,
Tamagawa numbers, Sha computation, rank upper bound, or comparison of
analytic and algebraic ranks. The full BSD conjecture is not proved
or implemented as an end-to-end formal contract.
