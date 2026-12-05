# Relative energy, weak–strong uniqueness and stability

This milestone connects the periodic continuum certificates to
the classical relative energy comparison of Leray–Hopf solutions
with sufficiently regular references. It includes exact polynomial
relative energy identities, residual-aware comparison estimates,
finite continuation-prefix stability, and global comparison under
the existing strict critical small-data condition.

## Relative energy identity

Use the normalized period-2*pi torus and viscosity nu>0.
For two solenoidal real fields u and v, write d=u-v and let
r_u, r_v be the full Leray-projected momentum residuals. The
bilinear difference splits exactly as

    B(u,u)-B(v,v) = B(u,d)+B(d,v).

The pairing of B(u,d) with d vanishes by incompressibility
and periodic integration by parts. Thus for smooth fields,

    (1/2) d/dt ||d||_2^2 + nu ||grad d||_2^2
       = - integral (d dot grad)v dot d + <r_u-r_v,d>.

The checker integrates this identity exactly over the requested
interval, including all discarded nonlinear frequencies and all
same-frequency time cross terms. It records transport cancellation,
signed relative stretching, dissipation and residual work separately.
No claim that either polynomial solves the PDE follows from an
exact balance.

```python
from mathos.research import navier_stokes_relative_energy as r
u = [{"k":[k,0,0],"j":0,"u":[[0,0],[1,0],[0,0]]}
     for k in (-1,1)]
c = r.polynomial_pair(u,[],1,1)
assert r.verify_pair(u,[],1,1,1,c)
```

## Residual-aware stability

For a smooth reference v define a nonnegative Fourier majorant
L(t) of the gradient operator norm by summing |k|_1 times the
component complex absolute masses of the time coefficients
multiplied by t^j. The verifier integrates this majorant exactly,
rather than sampling a maximum. Let J be its time integral and
R the squared spacetime L2 norm of the residual difference.

Write y=||u-v||_2^2 and y0=y(0). For any positive Young weight l,
the residual work satisfies 2|<r_u-r_v,d>| <= l*y + ||r_u-r_v||_2^2/l.
The relative energy inequality consequently gives

    y(t) + 2 nu integral_0^t ||grad d||_2^2
      <= y0 + R/l + integral_0^t (2 L(s)+l) y(s) ds.

If R=0, omit the l term and the R/l term. Since the quantity
on the left bounds y, the integral Gronwall inequality gives
a simultaneous distance and accumulated dissipation bound

    y(t) + 2 nu integral_0^t ||grad d||_2^2
      <= B exp(A),     B=y0+R/l, A=2J+lT,

for every time t in the horizon, or the reduced expressions
B=y0, A=2J when R=0. The checker stores B, A and ceil(2A).
For A>=0, exp(A)<=2^ceil(2A) (since exp(1)<4). No astronomical
power or exponential is materialized. This is a conservative
envelope, not a claim of optimal stability constants.

For any Leray–Hopf solution u with the supplied exact initial
data, the relative energy inequality with smooth v follows
by combining its global energy inequality, the energy identity
of v (including its residual), and the weak equation tested by
v. Smooth divergence-free test approximations in time and the
standard weak time representative justify the endpoint pairings.
The same bound therefore holds with r_u=0 and R the exact squared
residual norm of v. The sign of the reference residual is irrelevant
in the upper bound. The hypothesis is energy admissibility and
the weak equation, not merely distributional solvability. This
analytic weak comparison argument is documented rather than
fully mechanically refined.

```python
c = r.residual_stability(u,u,1,1,2)
assert r.verify_residual_stability(u,u,1,1,2,c)
```

## Stability and uniqueness on certified continuation prefixes

For the order-s>=1 Wiener continuation path of NS_CONTINUATION.md,
the spatial gradient has an integrable supremum bound. On a
successful slab the nominal gradient integral plus T times
the uniform path error e bounds the exact gradient integral.
The alternative bound T*U from the uniform Wiener norm is also
valid; use the smaller of the two. Both follow because the
order-s weight dominates |k|_1.

The certified mild path is an admissible strong reference
for the relative energy argument: it is continuous into the
order-one Wiener space, hence has bounded velocity and spatial
gradient on each slab, solves the projected equation, and has
the energy equality. One may justify the comparison by smooth
spatial Fourier approximations and time mollification, passing
the test pairings with the energy-class competitor; the projected
equation controls the time derivative in the appropriate dual
energy space. The usual relative energy inequality then holds
for a Leray–Hopf competitor with the same viscosity and unforced
equation, even if its own initial data are not small.

```python
from mathos.research import navier_stokes_continuation as cont
from mathos.research import navier_stokes_continuum as local
small = [{"k":[k,0,0],"j":0,"u":[[0,0],["1/10000",0],[0,0]]}
         for k in (-1,1)]
plan = [{"approximation":local.taylor(small,1,2),
         "horizon":"1/16","radius":"1/1000","smoothing":"3/2"}]
chain = cont.chain(small,1,1,plan)
c = r.continuation_stability(small,small,1,1,plan,chain)
assert r.verify_continuation(small,small,1,1,plan,chain,c)
```

The certificate recomputes the chain and includes only successful
slabs. The initial squared distance is calculated from the two
exact initial fields. The residual of the strong path is zero,
so the bound is y0 exp(2J). If the initial data coincide, the
prefactor is exactly zero and the weak–strong comparison implies
coincidence throughout the covered interval (in the usual
energy-class almost-everywhere sense). A failed slab contributes
no time coverage or uniqueness assertion beyond the checked
endpoint. A zero-length prefix supplies no positive-time result.

## Global comparison from the critical small-data certificate

NS_CRITICAL.md documents global smooth existence for finite
mean-zero Fourier initial data under the strict condition
M=X_-1(u0)<nu/9, with delta=nu/3-3M>0. In that regime it proves
the estimate

    integral_0^infinity X_1(u) <= M/delta.

Since X_1 controls the gradient supremum, the relative energy
envelope holds uniformly over all finite time intervals with
A=2M/delta and B equal to the initial squared L2 distance.
The comparator may have any represented initial data, subject
to being a Leray–Hopf solution of the same equation; no smallness
test on the competitor is used. Equal initial data give global
weak–strong uniqueness in the documented small-data class.
At or above the critical threshold the routine returns
inconclusive, not evidence of nonuniqueness.

```python
from mathos.research import navier_stokes_critical as crit
critical = crit.certify(small,1,[0,1])
c = r.global_stability(small,small,1,critical)
assert r.verify_global(small,small,1,critical,c)
```

This is a conditional consequence of the earlier analytic
small-data argument and the classical weak–strong principle,
not a new proof of either. It does not establish global
regularity of large-data competitors or uniqueness of arbitrary
large-data Leray–Hopf solutions without a strong reference.

## Verification

```sh
python -m unittest discover -s tests -p 'test_navier_stokes_relative_energy.py' -v
# In the pinned Mathlib checkout:
lake env lean /path/to/MathOS/formal/NSRelativeEnergy.lean
```

Six tests cover nonzero stretching, exact residual comparisons,
zero initial/residual error, certified and failed continuation
slabs, global critical stability, a symbolic frequency 10^80,
malformed inputs and tampering. Five scoped Mathlib contracts
cover residual Young absorption, scalar relative energy
bookkeeping, nonnegative dissipation, zero-prefactor uniqueness
and exponent composition. They do not fully formalize the PDE
relative energy inequality, integral Gronwall, or the continuum
construction. CI must confirm execution. There is no fixed
application-level frequency, degree, chain length or exponent
ceiling; exact arithmetic and finite resources remain constraints.
No Millennium Prize solution is claimed.
