# Robust Navier–Stokes continuation and conditional global regularity research

This milestone extends the local Wiener-space Galerkin certificates
of #396 with replayable time-slab continuation, a sufficient
infinite-horizon small-data criterion, and exact vorticity balances.
It does not prove global regularity for arbitrary smooth data.

## Robust continuation

```python
from mathos.research import navier_stokes_continuum as local
from mathos.research import navier_stokes_continuation as ns

initial = [
    {"k":[-1,0,0],"j":0,"u":[[0,0],["1/10000",0],[0,0]]},
    {"k":[1,0,0],"j":0,"u":[[0,0],["1/10000",0],[0,0]]},
]
v = local.taylor(initial,1,2)
plan = [{"approximation":v,"horizon":"1/16",
         "radius":"1/1000","smoothing":"3/2"}]
c = ns.chain(initial,1,2,plan)
assert c["status"] == "covered"
assert ns.verify_chain(initial,1,2,plan,c)
g = ns.global_from_chain(initial,1,2,plan,c,"1/100")
assert g["tail"]["status"] == "global_mild_solution"
assert ns.verify_global_from_chain(initial,1,2,plan,c,"1/100",g)
```

Use the same weighted Wiener space X_s and rational
Fourier/time-polynomial representation as GALERKIN_CONTINUUM.md.
A local slab starts with a finite rational center a and an
incoming uncertainty eta in X_s, rather than an assertion that
the unknown exact endpoint equals a. The actual initial state
must be real and divergence free. With the nominal initial
mismatch I, residual majorant E, time T and approximation
majorant V, its mild-map defect is bounded by

    D = eta + I + T E.

The checker requires a rational radius R and smoothing bound H
with H^2 nu >= 36 T, and

    D + H (2 V + R) R <= R,
    q = 2 H (V + R) < 1.

The contraction argument of #396 now applies uniformly to all
initial states within the incoming uncertainty ball. The error
in the resulting path is bounded both by R and, using the
fixed-point inequality, by D/(1-q). Its endpoint therefore
belongs to the ball of radius min(R,D/(1-q)) centered at the
exact rational polynomial endpoint. Chain replay uses this
outgoing uncertainty as the next incoming uncertainty; it
never substitutes the nominal endpoint for the actual solution.
All successful slabs share viscosity and weight order and
are contiguous. They concatenate by the semigroup property.
A failed slab does not extend the verified time horizon.
The chain records a successful prefix and an inconclusive
status if a requested sufficient condition fails.

adaptive_slab generates a full Taylor proposal from a nominal
center and tries successively quarter-length horizons, halving
H at each attempt. It requires the radius to strictly exceed
incoming uncertainty. The smoothing inequality is preserved.
For valid inputs and exact arithmetic, as T tends to zero the
nominal Taylor mismatch is zero, the residual contribution
tends to zero, and H tends to zero, so these sufficient
conditions eventually hold. The generator is lazy; a caller
can stop early. It does not guarantee progress to any prescribed
physical time, since outgoing uncertainties can accumulate,
time steps can shrink and available resources are finite.
It does not automatically build a global time mesh. The caller
provides the finite slab list to chain for exact replay.

## Infinite-horizon small-data criterion

For zero-mean data, use the exponentially weighted path norm

    sup_(t>=0) exp(nu*t/2) ||u(t)||_s.

The nonzero Fourier frequencies satisfy |k|_2 >= 1, and the
zero-frequency nonlinear divergence vanishes. The linear heat
evolution has weighted path norm at most M=||u(0)||_s.
For the bilinear term, after inserting the exponential
weights, the time kernel is bounded by

    3 sup_(x>=1) x exp(-(nu/2)*x^2*t).

Here 3 bounds the component l1 Leray norm, and
submultiplicativity of the Wiener weights handles convolution.
Write alpha=nu/2. For 0<t<=1/alpha use the bound
1/sqrt(alpha*t) before the factor 3, whose integral is 2/alpha.
For t>=1/alpha, the function x exp(-alpha*t*x^2) is
decreasing for x>=1, so its integral is bounded by
integrating exp(-alpha*t), giving exp(-1)/alpha <= 1/alpha.
The total integral, including the projection factor, is at
most 9/alpha = 18/nu. The extra input-time exponential
factor is at most one. The bilinear Duhamel operator
therefore has norm at most K=18/nu in this complete weighted
continuous path space.

The sufficient conditions for the zero-centered closed ball
of radius B are

    M + K B^2 <= B,
    2 K B < 1.

If both hold, Banach's theorem supplies a global mean-zero
mild solution in that ball, with

    ||u(t)||_s <= B exp(-nu*t/2),   t>=0.

This argument uses the heat semigroup, complete weighted
Wiener spaces and contraction mapping, with no finite
frequency or time truncation in the conclusion. Uniqueness
is within the certified ball. For sufficiently high selected
s this controls corresponding spatial derivatives; the
certificate does not formalize a bootstrap to all derivatives
or assert arbitrary-data global smoothness. Failure of the
criterion is inconclusive. No claim about singularities of
data outside the sufficient smallness class is made.

```python
c = ns.small_data(initial,1,2,"1/100")
assert c["bound"]["status"] == "global_mild_solution"
assert ns.verify_small_data(initial,1,2,"1/100",c)
e = ns.energy_bounds(initial,1,2,"1/100",c)
assert ns.verify_energy_bounds(initial,1,2,"1/100",c,e)
```

global_from_chain uses the endpoint center norm plus its
checked outgoing uncertainty as M, with the global tail
starting at the end of the successful chain. The actual
solution's mean is conserved by the equation, so a checked
zero-mean initial state supplies the mean-zero requirement
at that endpoint even if a nominal approximation has a mean.
The tail is attached only after complete chain replay.

## Energy and vorticity

For normalized spatial L2, the global small-data norm gives
kinetic energy at most B^2/2. When s>=1 it also gives
enstrophy at most B^2/2 and integrated gradient squared
at most B^2/nu, by squaring the exponential decay and
integrating it over the infinite horizon. For s>=2 it
bounds the squared L2 Laplacian by B^2. These are upper
bounds, not a general weak-solution energy inequality or
exact energy dissipation law.

```python
from mathos.research import navier_stokes_vorticity as vort
b = vort.certify(v,1,"1/16")
assert vort.verify(v,1,"1/16",b)
```

For any real solenoidal Fourier-time polynomial v the
checker computes omega=curl v and the entire convolution
of the vorticity advection and vortex stretching terms.
With r the projected differential residual it checks every
coefficient of

    omega_t - nu Delta omega + (v dot grad) omega
        - (omega dot grad) v = curl r.

Exact polynomial time integration and normalized Parseval
pairing give the enstrophy balance

    E(T) - E(0) + nu integral ||grad omega||_2^2
        - integral <omega,(omega dot grad)v>
        = integral <omega,curl r>.

The advective pairing vanishes by divergence freedom and
periodicity. The nonzero residual pairing is retained.
This is an identity for the supplied approximation, not
a certificate of exact continuum enstrophy equality
without a residual or of uniform vortex-stretching control
for arbitrary data.

## Verification and remaining limitations

```sh
python -m unittest discover -s tests -p 'test_navier_stokes_continuation.py' -v
# In the pinned Mathlib checkout:
lake env lean /path/to/MathOS/formal/NSContinuation.lean
```

Regression cases cover nonzero propagated uncertainty, failed
slabs, adaptive refinement, global-tail attachment, mean-zero
validation, smallness failure, energy bounds, nonzero vortex
stretching, tampering, an 80-slab chain and weight order 1000.
Five scoped Mathlib contracts cover the robust defect, scalar
contraction error, small-data ball, squared energy and
enstrophy bookkeeping. The semigroup estimates, completeness,
infinite-horizon contraction, vorticity PDE identity and Python
arithmetic are not end-to-end Lean refinements. CI execution
must be confirmed. There is no fixed application-level slab,
weight, polynomial degree or Fourier frequency ceiling;
large rational coefficients, full convolution and finite
resources remain practical constraints.

Scope is unforced incompressible periodic 3D Navier–Stokes,
represented finite Fourier initial data, finite polynomial
approximations and sufficient local or small-data global
conditions. General large-data continuation, arbitrary
Leray–Hopf weak solutions, general regularity criteria,
arbitrary-data singularity exclusion and a Millennium Prize
solution remain outstanding.
