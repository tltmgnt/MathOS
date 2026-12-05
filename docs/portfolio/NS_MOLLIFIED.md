# Resolvent-mollified evolution and suitable approximation research

This milestone implements divergence-preserving periodic smoothing,
regularized Galerkin Taylor proposals, exact mixed-advection pressure
and local energy accounting, and cutoff-independent energy budgets
with quantitative local defect decay at fixed regularization.

## Regularized equation

On the normalized period-2*pi torus, use the Fourier multiplier

    J_e = (1-e Delta)^(-m),   e>0, integer m>=1.

Its real scalar symbol j(k)=(1+e|k|^2)^(-m) belongs to (0,1],
is even, and is one at zero frequency. It preserves reality,
divergence freedom and the mean, and contracts every Fourier
Hilbert norm. The transported field is u and the advector is
a=J_e u. The equation is

    u_t - nu Delta u + (a dot grad)u + grad p = 0,
    div u = div a = 0.

In particular this is not the equation with a smoothed nonlinear
output; its advective structure cancels the global energy pairing.
The zero-mean pressure is sum_ij R_i R_j (u_i a_j).
The checker reconstructs it and independently verifies cancellation
of the gradient component of the full advective convolution.

```python
from mathos.research import navier_stokes_mollified as m
u = [{"k":[k,0,0],"j":0,"u":[[0,0],[1,0],[0,0]]}
     for k in (-1,1)]
c = m.smoothing(u,"1/100",1,2)
assert m.verify_smoothing(u,"1/100",1,2,c)
```

For x>=0 the first-power resolvent defect is at most x.
Telescoping 1-(1+x)^(-m) as a geometric sum gives a bound m*x.
Since the defect is also in [0,1], its square is at most m*x.
Consequently, on any finite interval,

    ||J_e u-u||_(L2_t L2_x)^2 <= m e integral ||grad u||_2^2.

At fixed m the right side tends to zero as e tends to zero for
a uniformly energy-bounded family. The lattice bound from
NS_WEAK_COMPACTNESS.md gives sum_k (1+|k|^2)^(-2)<64.
By Cauchy-Schwarz,

    ||J_e u||_infty^2 <= K_e ||u||_2^2,
    K_e = 64 max(1,1/e)^2.

The estimate is valid for m>=1 by symbol monotonicity. It can
deteriorate as e tends to zero. No simultaneous uniform-in-e
L-infinity estimate is assumed.

## Exact regularized Galerkin arithmetic

Project onto a symmetric cube of radius N and use the projected
regularized ODE. The finite-dimensional energy identity follows
from divergence freedom of the advector. Hence the ODE exists
globally, with

    sup ||u_N||_2^2 <= E = ||u_0||_2^2,
    integral ||grad u_N||_2^2 <= G=E/(2 nu).

The H^-3 derivative budget of NS_WEAK_COMPACTNESS.md applies
unchanged: each Fourier coefficient of u_N tensor J_e u_N
has Frobenius norm bounded by E. The regularized pressure has
spacetime squared L2 norm bounded by T K_e E^2.

The Taylor generator starts at the projected exact initial
polynomial and computes successive ODE Taylor coefficients by
the full projected convolution. A truncated Taylor series is
a candidate, not an exact ODE trajectory.

```python
chi = [{"k":[0,0,0],"j":0,"a":[1,0]}]
v = m.taylor(u,1,"1/100",3,4)
c = m.certify(v,chi,1,"1/100","1/8",4)
assert m.verify(v,chi,1,"1/100","1/8",4,1,c)
```

For phi=chi^2, with chi a real Fourier-time polynomial, the
checker computes the exact identity

    weighted kinetic energy change + nu integral phi |grad u|^2
      = integral e_u (phi_t + nu Delta phi)
        + integral (e_u a + p u) dot grad phi
        + integral phi u dot r,

where e_u=|u|^2/2 and r is the full regularized residual.
All time terms, pressure work and full discarded nonlinear
modes are retained. The resolved residual must vanish identically
for the candidate to qualify as an exact regularized Galerkin
polynomial. The certificate also bounds the difference from
the ordinary projected momentum residual in L2_t H^-3:
the squared bound is 64 E m e G, where for a candidate E
is its actual coefficient-based supremum bound and G its
exact gradient integral. This follows from the tensor Fourier
coefficient bound ||u||_2 ||u-J_e u||_2, the divergence symbol,
and the same lattice sum used for the derivative budget.

## Vanishing local Galerkin defects at fixed regularization

Let P_N and Q_N be the low and high cube projections. Let P
bound the absolute value of phi and L bound its spatial gradient
Euclidean norm uniformly. Fourier coefficient absolute sums give
explicit rational P,L for the represented cutoff.

The squared integrated high tail of the weighted velocity obeys

    ||Q_N(phi u_N)||_2^2
       <= H_N = 2 (P^2 G + L^2 T E)/(N+1)^2.

This uses Parseval, the first derivative tail bound and the
product rule. The discarded residual consists only of high
projected advection because time and diffusion are supported
inside the cube. The smoothed advector estimate gives

    ||Q_N r||_2^2 <= R_e = K_e E G.

By orthogonality and Cauchy-Schwarz,

    |integral phi u_N dot Q_N r|^2 <= H_N R_e.

At fixed e this tends to zero as N tends to infinity, with
explicit inverse-square dependence on N+1. Unlike the unregularized
bound in NS_SUITABLE_ENERGY.md, the second factor is uniformly
bounded at fixed regularization by the initial energy and viscosity.
The certificate computes this symbolic bound without allocating
a cube. The candidate checker uses the actual polynomial budgets
instead of incorrectly invoking an ODE energy law for a Taylor
candidate.

```python
b = m.budget(u,1,"1/100",1,chi,10**80)
assert m.verify_budget(u,1,"1/100",1,chi,10**80,1,b)
```

## Documented two-stage suitable approximation construction

First fix e and m. The uniform Galerkin budgets give compactness
in spacetime L2 by the explicit projection argument of
NS_WEAK_COMPACTNESS.md. The smoothed advectors converge strongly
in L2_t L-infinity_x because J_e is bounded from L2 to L-infinity.
With uniform energy bounds, the transported tensor converges
strongly in spacetime L2: split the difference into the product
of the bounded advector and the strong L2 velocity error, and
the product of the strong L2_t L-infinity_x advector error and
the bounded L-infinity_t L2_x limit velocity. The norm-one
pressure multiplier gives strong L2 pressure convergence.
For the local energy cubic flux, the difference of squared
velocities tends to zero in spacetime L1 and the advectors
are uniformly bounded; the other term tends to zero by
subsequence almost-everywhere-in-time convergence of the
advectors in L-infinity and dominated convergence against
the fixed integrable squared limit velocity. Pressure flux
passes by strong L2 convergence. The spatially weighted
dissipation is lower semicontinuous. For time-compact tests
the endpoint terms are zero; the local defects just estimated
vanish. These facts yield the regularized local energy inequality
and the weak regularized equation. The same argument extends
from represented square tests to smooth nonnegative tests
by approximation of sqrt(phi+delta) followed by delta->0 on
compact time intervals, or directly by using the smooth
cutoff derivative bounds. In the square approximation one
can use an outer smooth time cutoff equal to one on the
support of phi to preserve vanishing endpoint values.

Next send e to zero with fixed m. The uniform energy and
H^-3 derivative budgets again give strong L2 velocity
subsequences, and the smoothing difference bound gives the
same strong L2 limit for the advectors. Both fields retain
the uniform energy-space bounds since J_e contracts H1
and L2. Classical three-dimensional Sobolev interpolation
gives uniform L^(10/3) spacetime bounds and hence strong L3
convergence. The transported tensor converges strongly in
L^(3/2), so classical periodic L^(3/2) Calderon-Zygmund
boundedness of the double Riesz transforms gives pressure
convergence in L^(3/2) in the zero-mean gauge. Thus cubic
and pressure flux terms pass against fixed smooth tests.
The linear energy terms pass by strong L2 and dissipation
by weak lower semicontinuity. With the distributional
equation and the standard initial trace/global energy
argument this is the classical suitable weak existence
framework on the torus.

This second limit explicitly depends on the classical Sobolev
and Lp pressure theorems. Neither a numerical Lp constant
nor a full formal refinement of these theorems is provided
here. The implementation does not construct an infinite
limit or verify suitability of an arbitrary input sequence.
It uses the ordered limits N->infinity at fixed e, then e->0;
no bound independent of e on H_N R_e is claimed. There is
no arbitrary-data smoothness conclusion.

## Verification

```sh
python -m unittest discover -s tests -p 'test_navier_stokes_mollified.py' -v
# In the pinned Mathlib checkout:
lake env lean /path/to/MathOS/formal/NSMollified.lean
```

Five regression cases cover exact multiplier and mean behavior,
mixed pressure reconstruction, Taylor residual cancellation,
localized work, fixed-e defect decay, sparse frequencies and
cutoffs 10^80, regularization 10^-160, invalid inputs and
tampering. Five scoped Lean arithmetic contracts cover
multiplier contraction, resolvent defect, squared smoothing
error, leakage products and inverse-cutoff tolerance. CI
confirmation is required. No fixed application-level degree,
frequency, cutoff or regularization resolution ceiling is
imposed; exact convolution and rational arithmetic still
consume finite resources. Euclidean suitable weak limits,
quantitative general Lp constants, analytic kernel refinement
and arbitrary-data global regularity remain outstanding.
No Millennium Prize solution is claimed.
