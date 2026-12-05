# Time-dependent Lyapunov metrics and invariant nonlinear references

This milestone extends NS_INTERACTION_GEOMETRY.md and
NS_NEAR_INVARIANT.md to a certified finite invariant nonlinear ODE
reference, not just a heat orbit. It synthesizes quadratic fluctuation
metrics, verifies their polynomial derivative identities, and uses
their infinite-time dissipation budgets in a critical perturbation
barrier. The functional analytic implications are documented, not
fully kernel refined.

## Invariant ODE and quadratic metrics

Replay the exact full Fourier closure certificate for the supplied
independent real solenoidal basis b_i and reference initial field v0.
The certificate supplies the exact real coordinates x0, the diffusion
matrix L, and each polarized quadratic coefficient N_ij of the full
equation x'=Lx+sum_(i<=j) N_ij x_i x_j. If closure fails, no reference
ODE conclusion is admitted. The global reference exists by the
positive definite full energy Gram and finite-dimensional energy
argument of NS_INTERACTION_GEOMETRY.md.

The constant mean is conserved by the full periodic equation.
Let S be the union of nonzero basis frequencies. For any nonnegative
integer s, form the rational fluctuation metric and its dissipation:

    G_s[i,j] = sum_(k in S) |k|^(2s) Re <b_i,k,b_j,k>
    E_s(x) = x^T G_s x
    D_s(x) = x^T G_(s+1) x.

These are positive semidefinite on the entire coordinate space.
They can be degenerate on pure mean directions. On the mean-zero
fluctuation fields they are positive definite in the field norm.
The full energy Gram, not the fluctuation Gram, controls all
reference ODE coordinates for global existence. The checker
constructs exact LDL factorizations of G_s and
G_(s+1)-lambda G_s, where lambda is the minimum nonzero squared
frequency in S (one by convention if S is empty).

The linear identity L^T G_s+G_s L=-2 nu G_(s+1) is checked entry by
entry. The derivative contribution from the quadratic vector
field is the cubic polynomial

    2 sum_(i<=j,l) (G_s N_ij)_l x_i x_j x_l.

The checker collects all coefficients by sorted index triple.
It requires exact zero for every coefficient, establishing
cancellation for every real coordinate vector, not merely for
the represented initial state. Otherwise it returns the nonzero
cubic coefficients and metric_cubic_obstructed. That obstruction
is specific to the chosen functional and exact cancellation
condition; it does not refute invariance or global existence.
For s=0 the usual fluctuation energy identity gives cancellation.

When successful,

    E_s' = -2 nu D_s,
    D_s >= lambda E_s.

The time-dependent quadratic functional
exp(2 nu lambda t) E_s(x(t)) is nonincreasing. Its rate is stored
exactly; no exponential is evaluated to assert the identity.
In addition, integration and nonnegativity give

    integral_0^infinity D_s <= E_s(x0)/(2 nu).

The finite weighted Cauchy-Schwarz inequality on S gives

    Y_0(v-mean)^2 <= C_s D_s,
    C_s = sum_(k in S) |k|^(-2s-2).

Thus J_s=C_s E_s(x0)/(2 nu) bounds the infinite-time integral of
the squared critical mass of the reference fluctuation. Unlike
a heat-shell integral, this bound requires no assumption that
the nonlinear reference is a heat solution. All quantities
are computed exactly in the finite coordinate system.

## Perturbation criterion around the reference

The candidate data u0 and reference v0 must have exactly the same
constant mean. In the difference equation the common mean advection
acts by a purely imaginary scalar Fourier multiplier. It makes
no contribution to the derivative of the mode lengths; the mean
has zero spatial gradient. The perturbation w=u-v is mean zero.
The previous Euclidean critical inequality therefore holds with
the fluctuation mass V(t)=Y_0(v(t)-mean):

    a' + nu b <= z^2+2 V z,
    z^2 <= a b,

where a=Y_-1(w), z=Y_0(w), b=Y_1(w). Given a strict radius
0<R<nu, delta=nu-R, and an outward rational bound M on a(0),
the certificate tests

    M * 2^ceil(4 J_s/delta) < R.

This implies the strict Gronwall barrier of NS_NEAR_INVARIANT.md.
The same symbolic integrated perturbation budgets follow:
B=2(M+R*2J_s/delta)/delta bounds integral b, except the exact
zero perturbation has B=0. Then integral z^2<=R B and
integral Y_0(u-mean)^2<=2(J_s+R B).
These give uniform higher-order bounds for each symmetric
Galerkin cube containing the reference basis support and initial
data. The reference ODE is an exact solution inside every such
cube, so subtracting it does not create a projection residual.
The common mean advection cancels at all homogeneous orders.
The documented higher-order compactness argument gives global
smoothness of the periodic solution. This is conditional on
the already documented analytic theorems, not a complete
mechanical proof of the Navier-Stokes continuum construction.

The conservative exponent is stored symbolically and compared
using the earlier exact bit-length method. The reference can
have a nonzero mean of arbitrary magnitude. For example, the
constant mean in the x direction advects a sine/cosine shear
in that direction, producing nonzero projected nonlinearity.
The three-dimensional real span of the mean and two shear
phases is invariant. With mean amplitude 10^100 and shear
Fourier amplitudes one, the fluctuation J_0 bound is two at
viscosity one. A perturbation of critical size 2^-20 meets
the barrier R=1/2 despite the enormous reference mean.
This example is not a new arbitrary-large fluctuating-data
theorem; constant advection is equivalent to a Galilean shift.

```python
from mathos.research import navier_stokes_lyapunov as l

mean = [{"k":[0,0,0],"j":0,"u":[[1,0],[0,0],[0,0]]}]
cos = [{"k":[k,0,0],"j":0,"u":[[0,0],[1,0],[0,0]]}
       for k in (-1,1)]
sin = [{"k":[k,0,0],"j":0,"u":[[0,0],[0,k],[0,0]]}
       for k in (-1,1)]
basis = [mean,cos,sin]
v = mean+cos
u = v + [{"k":[0,k,0],"j":0,"u":[["1/1048576",0],[0,0],[0,0]]}
         for k in (-2,2)]
c = l.perturbation(u,basis,v,1)
assert l.verify_perturbation(u,basis,v,1,0,None,64,None,c)
assert c["status"] == "global_invariant_perturbation"
```

## Automated reference and functional discovery

Given a closed span, project the exact initial field orthogonally
onto it using the full positive definite rational Gram matrix.
The coordinates solve G x=b, with b_i=<u0,b_i>. The checker
reconstructs the reference and verifies orthogonality of the
error to every basis field and the exact Pythagorean identity.
This gives the nearest L2 reference in the span, not necessarily
the best critical-norm reference. If the projected mean differs,
return mean_incompatible rather than modifying the data. This
does not rule out a constrained mean-matching projection or
other reference in the same span.

discover_projected then checks the supplied metric orders and
selects the successful criterion with the smallest J_s. For
a reference containing two widely separated amplitudes and
frequency shells, a higher-order functional may reduce J_s;
there is no assertion of monotonicity with order or global
optimality over all metrics.

```python
c = l.discover_projected(u,basis,1,[0,1])
assert l.verify_projected(u,basis,1,[0,1],None,64,None,c)
```

The lazy refine stream dovetails all nonnegative metric orders,
all interior dyadic radii, and arbitrarily fine radical precision
for each pair. Every finite stage checks finitely many candidates.
There is no predetermined application-level order, radius or
precision ceiling. A success stops the stream; otherwise it
may run indefinitely. The caller supplies a basis (for example
from the earlier lazy closure search); this module does not
automatically schedule every possible invariant basis, and does
not replace the legacy continuation strategy or checkpoint format.

## Verification and limitations

```sh
python -m unittest discover -s tests -p 'test_navier_stokes_lyapunov.py' -v
# From the pinned Mathlib checkout:
lake env lean /path/to/MathOS/formal/NSLyapunov.lean
```

Six regression cases cover non-heat nonlinear references,
exact mean conservation requirements, time-weighted decay,
multiple-shell metric selection, orthogonal reference discovery,
nonclosed spans, zero-dimensional spans, symbolic growth,
sparse frequencies 10^80, metric order 30 and higher-order
estimate 1000, invalid inputs and tampering. Six scoped Lean
contracts cover decay algebra, exponential weighting, integrated
dissipation, comparison of mass budgets, projection distance
and cancellation. The exact polynomial coefficient checker,
LDL arithmetic, derivative identities, infinite-time integration,
Gronwall and PDE limit argument are not fully kernel refined.
CI must confirm the new regression and formal checks.

The metric family here consists of homogeneous Sobolev fluctuation
quadratics and their exponential time weights, not arbitrary
time-dependent positive matrices or higher-degree Lyapunov
functions. General non-invariant reference approximations,
critical-norm optimal projection, general polynomial Lyapunov
synthesis, Euclidean data and arbitrary-data global regularity
remain unresolved. Finite computational resources remain constraints.
No Millennium Prize solution is claimed.
