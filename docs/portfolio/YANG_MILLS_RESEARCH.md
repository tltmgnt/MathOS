# Yang–Mills research: exact lattice gauge algebra and finite spectral bounds

This milestone implements classical lattice gauge configurations with
Gaussian rational SU(n) matrices, the Wilson plaquette action and
replayable finite-dimensional spectral-gap lower bounds. It is not a
construction of four-dimensional quantum Yang–Mills theory.

## Exact gauge algebra

```python
from mathos.research.yang_mills_engine import (
    action, verify_action, gauge_transform, gauge_certificate, verify_gauge,
)
from mathos.research.analytic_intervals import unpack

R = [[[0,1],[0,0]],[[0,0],[0,-1]]]
S = [[[0,0],[1,0]],[[-1,0],[0,0]]]
shape = [1,1]
links = [{"x":[0,0],"mu":0,"u":R},{"x":[0,0],"mu":1,"u":S}]
c = action(2,shape,links)
assert verify_action(2,shape,links,c)
assert unpack(c["action"]) == 2
gauges = [{"x":[0,0],"g":R}]
g = gauge_certificate(2,shape,links,gauges)
assert verify_gauge(2,shape,links,gauges,g)
```

Every complex entry is a pair of exact rationals. The engine checks
U†U=I and det U=1, rejecting matrices outside SU(n).
Traceless anti-Hermitian matrices and their commutator give a rational
subalgebra of su(n). The number of colors n>=2, lattice dimension and
periodic extents are caller-selected. Sparse missing links and missing
gauge transformations default to the identity; certificate computation
enumerates all links or plaquettes as needed.

The oriented plaquette is

    P(x,mu,nu) = U_mu(x) U_nu(x+mu) U_mu(x+nu)† U_nu(x)†.

The normalized Wilson action (unit coupling coefficient) sums
1-Re tr(P)/n over sites and unordered direction pairs.
Under U_mu(x) -> G(x) U_mu(x) G(x+mu)†, neighboring gauge factors
cancel and P transforms by conjugation at x. The trace and action
are unchanged. The certificate checks every plaquette covariance
identity, both configurations and both actions using exact arithmetic.
These are finite classical observables, not expectations under a
quantum measure.

## Finite covariant spectral bounds

```python
from mathos.research.finite_spectral_gap import lattice_gap, verify_lattice_gap

c = lattice_gap(2,[4],[],2)
assert c["status"] == "lower_bound"
assert verify_lattice_gap(2,[4],[],2,c)
```

The classical covariant Laplacian in the fundamental representation
is the realification of the quadratic form

    Q(v) = sum_(x,mu) ||v_x - U_mu(x) v_(x+mu)||².

The trivial four-site cycle has first positive eigenvalue 2.
The same certificate machinery supports arbitrary finite real
symmetric rational operators H. Given a positive proposed delta,
invertible row-operation witnesses determine ker H and a basis B
of its Euclidean orthogonal complement. The certificate gives
a nonnegative diagonal factorization

    B^T(H-delta I)B = L D L^T,  D_j >= 0.

The verifier reconstructs the two nullspaces from checked rank
transcripts and checks the matrix identity directly; it does not
trust a floating-point eigensolver. Hence H is positive on its
nonzero sector and every positive eigenvalue is at least delta.
When the complementary sector is empty, no_positive_sector is
reported, not a gap. Failure to find a factorization is reported
as inconclusive, not proof of a zero gap. The operator and delta
are explicitly bound in the certificate.

This is a finite-operator inequality, not a quantum vacuum spectral
gap. In particular a finite torus Laplacian can have a gap that
shrinks to zero as lattice extents grow. No uniform continuum or
infinite-volume bound follows.

## Formal verification and scope

formal/GaugeResearch.lean supplies four pinned Lean/Mathlib contracts:
abstract plaquette covariance, trace invariance under inverse
conjugation, nonnegative weighted squares and positive-sector
inequalities. They do not constitute full refinement of the Python
matrix operations or spectral checker.

```sh
python -m unittest discover -s tests -p 'test_yang_mills_engine.py' -v
# From the pinned Mathlib checkout:
lake env lean /path/to/MathOS/formal/GaugeResearch.lean
```

Tests cover exact SU(2) and SU(3), noncommuting plaquettes, pure gauge
in four dimensions, finite spectral bounds, gauge transformations,
self-loops, tampering, 900 plaquettes and a 70-dimensional operator.
CI execution must be confirmed.

No fixed application-level lattice volume, matrix dimension or
certificate-size ceiling is introduced. Exact rational coefficient
growth, dense matrices, lattice enumeration and repeated replay remain
practical constraints. The action verifier shares producer arithmetic.
Quantum measure construction, reflection positivity, reconstruction,
renormalization, physical Hamiltonians, infinite-volume and continuum
limits, and a uniform positive quantum mass gap remain outstanding.
No Yang–Mills existence theorem or Millennium Prize solution is claimed.
