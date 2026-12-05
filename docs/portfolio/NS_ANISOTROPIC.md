# Direction-adapted quadratic Fourier norms

This milestone couples the divergence symbol, Leray projection and
diffusion using a Euclidean frequency norm and an automatically
selected positive definite coefficient metric. It strengthens the
critical small-data route in NS_CRITERION_SYNTHESIS.md and allows
arbitrarily large passive components in an invariant frequency plane.
It is not a general anisotropic large-data theorem.

## Exact support geometry and metric

Work on the unforced normalized three-dimensional torus, with positive
viscosity and finite real mean-zero solenoidal Fourier initial data.
The rank of the occupied frequencies is calculated by integer cross
products and dot products. Rank zero or one has no nonzero projected
nonlinearity: for collinear frequencies p and q, q dot u_p=0 by
solenoidality. The exact solution is the modewise heat evolution
u_k(t)=exp(-nu |k|^2 t) u_k(0), with no amplitude restriction.

If the support has rank two, its integer plane normal n is primitive
and has a canonical sign. All future Fourier interactions stay in
n dot k=0, because the plane is closed under addition. Diffusion and
the Leray projector also preserve frequency support. Define the
orthogonal normal projector Q=n n^T/(n dot n), and for 0<eta<=1

    G = I-Q+eta^2 Q.

Its eigenvalues are 1 on the plane and eta^2 on the normal. Thus
G is strictly positive definite, with eta^2 I <= G <= I. It commutes
with every nonzero Leray projector in the plane: the longitudinal
projection along k removes a tangent component and leaves the
normal component unchanged. Consequently P_k is a contraction
in the G norm on complex vectors, using the real and imaginary
parts independently. For full-rank data the engine uses G=I.

For k in the plane, complex Cauchy-Schwarz gives
|k dot u| <= |k|_2 |u|_G, since the normal component is invisible
to this divergence symbol. The exact diffusion symbol is
|k|_2^2. These three facts remove both the separate component-l1
Leray constant and the l1-to-l2 diffusion loss from the previous
template. The output includes the rational metric matrix and its
positive eigenvalue bounds, checked by reconstruction. The proof
of positivity is by the orthogonal decomposition, not numerical
eigenvalue sampling.

## Critical regularity argument

Use weighted Fourier norms

    Y_s = sum_(k != 0) |k|_2^s sqrt(u_k^* G u_k).

The full divergence-form bilinear term satisfies
||B(u,u)||_Y_-1 <= Y_0^2, since the output frequency in the
divergence is canceled by the critical weight, and the commuting
Leray operator contracts the coefficient norm. The zero output
mode of the divergence is zero. On each symmetric cubic Galerkin
trajectory, set a=Y_-1, z=Y_0, b=Y_1. Then

    a' + nu b <= z^2 <= a b.

For an initial upper bound M<nu, the same barrier argument as
NS_CRITICAL.md gives delta=nu-M>0, a(t)<=M, integral b<=M/delta,
and integral z^2<=M^2/delta. For any nonnegative integer s,
the triangle inequality for Euclidean frequencies and convolution give

    Y_s' + nu Y_(s+2) <= C_s Y_0 Y_(s+1),
    C_s = 2^(s+1).

Cauchy-Schwarz interpolates Y_(s+1)^2<=Y_s Y_(s+2).
Young absorption gives

    Y_s' + (nu/2) Y_(s+2)
      <= (C_s^2/(2 nu)) Y_0^2 Y_s.

The symbolic Gronwall exponent is C_s^2 M^2/(2 nu delta).
With eta>0 fixed, equivalence to the Euclidean coefficient norm
gives finite bounds at every order in the ordinary Fourier spaces.
Finite-mode Arzela-Ascoli, the higher-order tail bounds and the
diagonal argument documented in NS_CRITICAL.md therefore give
a smooth global solution for represented data satisfying this
criterion. This is a documented analytic implication, not a full
kernel-checked Fourier/PDE construction. For G=I it recovers the
classical Euclidean Fourier critical small-data estimate with
threshold nu, in a norm different from the previous component-l1
and l1-frequency norm; their numerical thresholds are not directly
comparable without norm conversion.

## Adaptive normal weighting

Let A be the critical sum of Euclidean tangent coefficient lengths,
and B the analogous normal sum. The critical metric norm is
bounded by A+eta B. Given rational upper bounds A_U<nu and B_U>0,
choose

    eta = min(1,(nu-A_U)/(2 B_U)).

Then A_U+eta B_U<nu, irrespective of the magnitude of B_U.
When B_U=0 use eta=1. The checker also computes the direct
metric critical norm enclosure and keeps the tighter upper bound.
This permits large normal velocities in plane-invariant flows,
whose normal component is passive in the active planar advection.
The metric can be highly ill-conditioned; the positive eigenvalue
lower bound is retained, not rounded to zero.

Each squared coefficient contribution times |k|^(2s) is rational,
including negative integer orders. Perfect rational squares are
recognized exactly; otherwise outward dyadic root intervals are
computed by integer square roots. No floating point is used.
The sum of lower and upper endpoints encloses each Fourier norm.
A lower bound on A at least nu obstructs this particular
normal-weight family, not global regularity. If the interval
straddles the strict threshold, the lazy refinement generator
doubles precision until it proves a sufficient criterion or
a template obstruction. It does not promise termination at
an unresolved boundary. Full-rank support has only the
isotropic route in this implementation.

```python
from mathos.research import navier_stokes_anisotropic as a

u = [{"k":[i,0,0],"j":0,"u":[[0,0],["1/10",0],[1000,0]]}
     for i in (-1,1)]
u += [{"k":[0,i,0],"j":0,"u":[["1/10",0],[0,0],[1000,0]]}
      for i in (-1,1)]
w = a.synthesize(u,1)
assert a.verify_synthesis(u,1,64,None,w)
assert w["status"] == "sufficient_criterion_found"
```

Here A=2/5, B=4000, eta=3/40000, and the actual metric critical
norm is exactly 1/2. The old scalar-component criterion is
inconclusive. The normal can be any primitive integer vector,
not merely a coordinate axis. The certificate does not claim
that small active norm is necessary for planar regularity.

## Opt-in strategy integration

assess_strategy first replays the existing strategy assessment
from the exact initial data and the supplied continuation prefix.
If that assessment is prefix_only, mean-zero initial data receive
the directional synthesis attempt at the requested precision.
Successful directional criteria change the wrapper status to
global_directional, with the entire base certificate retained.
The legacy strategy versions and persistent search behavior are
unchanged; this wrapper is opt-in, not an automatic change to
existing checkpoint scheduling.

```python
w = a.assess_strategy(u,1,1,[])
assert a.verify_strategy(u,1,1,[],w)
```

## Verification and scope

```sh
python -m unittest discover -s tests -p 'test_navier_stokes_anisotropic.py' -v
# In the pinned Mathlib checkout:
lake env lean /path/to/MathOS/formal/NSAnisotropic.lean
```

Six regression cases exercise full-rank critical estimates,
large passive components, oblique invariant planes, exact
collinear cancellation with large amplitudes and frequencies,
500-bit root bounds, precision doubling, strategy replay and
tampering. Six scoped Lean contracts cover projection energy,
normal preservation, metric positivity bound, contraction,
weight selection and plane closure. They do not prove the
complete analytic continuum implication. No fixed application
frequency, order, amplitude or precision ceiling is imposed;
finite resources and rational bit growth remain. General
full-rank anisotropic metric optimization, non-invariant
directional support, Euclidean data, large active planar data
and arbitrary-data global regularity remain outstanding.
No Millennium Prize solution is claimed.
