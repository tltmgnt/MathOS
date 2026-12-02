# Polynomial invariant transport (R12)

This opt-in synthesis route connects discrete dynamics and polynomial
invariant algebra through explicitly supplied maps. Let F: Q^n -> Q^n
be the target dynamics, G: Q^m -> Q^m the source dynamics, and H:
Q^n -> Q^m a polynomial bridge. If H(F(x)) = G(H(x)) and P(G(y)) =
P(y), then P(H(F(x))) = P(H(x)). The dimensions need not coincide.
A bridge need not be invertible. A constant pullback is rejected as
uninformative, and the constant coefficient of a nonconstant pullback
is removed without changing its conservation identity.

The source and target use the polynomial-map contract of the
conservation engine; the bridge uses the same canonical sparse
rational encoding. For example:

```python
from fractions import Fraction
from mathos.research.operator_algebra import _encode
from mathos.research.polynomial_conservation import polynomial_map, candidate
from mathos.research.invariant_transport import bridge, transport, verify

G = polynomial_map(1, [_encode({(1,): Fraction(-1)})])
P = candidate(G, _encode({(2,): Fraction(1)}))
F = polynomial_map(2, [_encode({(1,0): Fraction(-1)}),
                      _encode({(0,1): Fraction(1)})])
H = bridge(2,1,[_encode({(1,1): Fraction(1)})])
item = transport(F,G,H,P)
print(verify(F,G,H,P,item,work_cap=100000))
```

The known source law y^2 is transferred to x^2 z^2. The checker
recomputes the source law, every component of the bridge equality,
and the resulting target law by exact rational coefficient
comparison. A content-bound certificate includes both system IDs,
bridge ID, source integral ID and the exact transported candidate.
No transfer is accepted on analogy alone.

Optional prove(memory,F,G,H,P,item,work_cap=...,check_cap=...)
generates the source law, every unexpanded bridge identity and target
law as separate Mathlib rational ring goals. It admits them and
freshly replays an ordered conjunction with explicit native theorem
dependencies. The target law receives its own proof rather than
being asserted by the transfer engine. The separate Lean file
formal/InvariantTransport.lean states abstract pullback and bridge
composition lemmas. The executable sparse decoder is not formally
refined to these lemmas; the bundle is not itself a derivation using
the abstract lemma. No automatic bridge discovery or unrestricted
cross-domain theorem synthesis is asserted.

The checker uses renewable instrumented work grants, not a complete
memory/bit-complexity/wall-time limit. The proof bundle needs enough
checks for its dependency closure. Quarantined source proof records
invalidate the bundle. Tests cover dimension change, affine offset,
invalid bridges, constant pullbacks, tampering and optional real
Mathlib replay. R12 remains partial.

```sh
python -m unittest discover -s tests -p 'test_invariant_transport.py' -v
```
