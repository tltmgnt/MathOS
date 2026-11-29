# Near-invariant stability around large exact heat solutions

This milestone builds on NS_INTERACTION_GEOMETRY.md and
NS_ANISOTROPIC.md. It verifies a sufficient critical perturbation
criterion around a finite exact periodic heat solution, including
large three-dimensional Beltrami references. It does not assume
arbitrary invariant or near-invariant trajectories are smooth.

## Reference and distance

Given real solenoidal mean-zero finite Fourier initial fields u0 and
v0, require the complete heat-orbit certificate for v0. In particular
every nonlinear interaction group with the same sum of Laplacian
eigenvalues must vanish. Instantaneous cancellation alone does not
qualify. Then v(t)=exp(nu*t*Delta)v0 solves the projected unforced
periodic equation globally. Set w=u-v and use the Euclidean coefficient
critical norms

    Y_s(w) = sum_(k!=0) |k|^s |w_k|_2.

The checker computes the exact difference coefficients, the exact
squared normalized L2 distance, and a rational enclosure of Y_-1(w0).
Write M for the upper endpoint. Each radical is enclosed independently
by the exact arithmetic of NS_ANISOTROPIC.md.

For each occupied reference shell d=|k|^2, compute an outward
rational upper bound C_d on the sum of Euclidean coefficient lengths.
The time-dependent reference Y_0 norm is bounded by

    V(t) = sum_d C_d exp(-nu*d*t).

The nonzero shell rates imply that the square is integrable and give
the exact rational majorant

    J = integral_0^infinity V(t)^2 dt
      = sum_(d,e) C_d C_e/(nu*(d+e)).

The code retains every shell mass. No time horizon, time sampling,
frequency truncation or guessed decay rate is used for this integral.

## Critical perturbation barrier

The difference equation has projected nonlinear terms B(w,w),
B(v,w) and B(w,v), since v has vanishing projected self-interaction.
For the Euclidean coefficient norm and frequency weights the
Leray contraction and divergence estimate yield, with
a=Y_-1(w), z=Y_0(w), b=Y_1(w),

    a' + nu b <= z^2 + 2 V z,
    z^2 <= a b.

Choose a positive rational R<nu and set delta=nu-R. On an interval
where a<=R, Young's inequality with the interpolation factors gives

    a' + (delta/2)b <= (2/delta) V^2 a.

Consequently a(t)<=M exp(A) with A=2J/delta, on that interval.
If M exp(A)<R, continuity and a first-contact argument prevent
the perturbation from reaching the barrier. The implementation
uses the sufficient rational test

    M * 2^ceil(2A) < R,

because exp(A)<=2^ceil(2A) for nonnegative A. The exponent is stored
symbolically. For M>0, comparison uses the bit lengths of the cross
multiplied positive integers; an integer shift is performed only
when the two lengths match, hence is bounded by the size of the
already represented comparison integer. M=0 is handled separately.
Even for an exponent of order 10^200 no enormous power is allocated.
Equality at the barrier is inconclusive.

Integrating the absorbed inequality gives

    integral b <= 2(M+R A)/delta = B,
    integral z^2 <= R B.

For exact zero perturbation use B=0. By the squared triangle inequality,
the full velocity satisfies

    integral Y_0(u)^2 <= 2(J+R B).

The higher-order Fourier inequality of NS_ANISOTROPIC.md then gives
finite bounds at every nonnegative integer order s, with symbolic
Gronwall exponent 2^(2s+2)*2(J+R B)/(2 nu).

For the continuum argument take symmetric Galerkin cubes containing
all the reference modes (and eventually all the initial modes).
The exact finite heat reference solves each such projected equation.
The difference inequality, strict barrier and higher-order bounds are
uniform over these cubes. The finite-mode compactness and diagonal
tail argument described in NS_CRITICAL.md and NS_ANISOTROPIC.md
therefore gives a global smooth periodic solution. The proof is a
documented analytic dependency, not an end-to-end Lean refinement.
This criterion is sufficient, not necessary. Failure gives no
singularity or nonuniqueness evidence.

```python
from mathos.research import navier_stokes_near_invariant as n
v = [{"k":[k,0,0],"j":0,"u":[[0,0],[1,0],[0,0]]}
     for k in (-1,1)]
u = v + [{"k":[0,k,0],"j":0,"u":[["1/1048576",0],[0,0],[0,0]]}
         for k in (-2,2)]
c = n.certify(u,v,1)
assert n.verify(u,v,1,None,64,None,c)
assert c["status"] == "global_perturbation_criterion"
```

In this example J=2, R=1/2, A=8, and the conservative dyadic
exponent is 16. The perturbation distance is 2^-20, so the
strict rational barrier holds. The full initial field does not
meet the Euclidean small-data threshold at viscosity one.
Its interaction with the reference is genuinely nonlinear.

## Reference and radius discovery

The automatic finite reference proposer considers the full initial
field, its individual Laplacian shells, each positive and negative
helical projection on shells of integer frequency length, and zero.
Duplicate fields are removed exactly. Each reference is checked
by the complete heat-orbit criterion, and only a successful
perturbation certificate is selected. No false assumption of
invariance of a shell or of a mixed helical field is made.
These proposals are not exhaustive over all heat solutions.

The lazy refinement generator dovetails the dyadic radii in (0,nu)
and unbounded precision doubling. At each diagonal stage it checks
finitely many choices, and any fixed interior dyadic radius receives
arbitrarily fine root enclosures if the stream continues. There is
no fixed radius resolution or refinement-depth ceiling. A valid
certificate terminates the stream; otherwise it can run indefinitely.
The conservative integer exponent may itself prevent a certificate
even when a sharper analytic exponential estimate would work.

```python
c = n.discover(u,1)
assert n.verify_discovery(u,1,None,64,None,c)
assert c["status"] == "sufficient_criterion_found"
```

The opt-in strategy wrapper first replays the interaction geometry
assessment, then tries perturbation discovery on unresolved mean-zero
data. Legacy certificates and persistent scheduling remain unchanged.
A finite reference search failure is unresolved, not an obstruction
to arbitrary-data regularity.

## Verification boundary

```sh
python -m unittest discover -s tests -p 'test_navier_stokes_near_invariant.py' -v
# In the pinned Mathlib checkout:
lake env lean /path/to/MathOS/formal/NSNearInvariant.lean
```

Six regression cases cover a genuinely nonlinear perturbation beyond
the small-data criterion, strict barrier equality, a refuted reference,
a symbolic exponent of order 10^200, multiple reference shells, sparse
frequency 10^80, order 1000, 500-bit precision, automatic reference and
radius discovery, strategy replay, invalid inputs and tampering.
Six scoped Lean contracts cover mixed Young absorption, margin
algebra, the integrated budget, total squared mass, strict envelope
comparison and zero perturbation. They do not formalize Gronwall,
the first-contact argument or the entire Fourier continuum limit.

No fixed application-level amplitude, frequency, order, radius
resolution or precision ceiling is imposed. Exact arithmetic,
coefficient growth and finite resources remain constraints.
General time-dependent invariant ODE references, sharper growth
optimization, nonzero-mean and Euclidean extensions and arbitrary-data
global regularity remain outstanding. No Millennium Prize solution
is claimed.
