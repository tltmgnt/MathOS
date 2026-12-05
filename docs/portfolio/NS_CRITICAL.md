# Scale-critical Navier–Stokes estimates and regularity diagnostics

This milestone adds a homogeneous Fourier small-data criterion that is
invariant under integer Navier–Stokes dilations, together with
cutoff-independent a priori estimates and finite-interval continuation
diagnostics. It does not settle the large-data regularity problem.

## Critical norm and scaling

```python
from mathos.research import navier_stokes_critical as ns
u = [{"k":[k,0,0],"j":0,"u":[[0,0],["1/100",0],[0,0]]}
     for k in (-1,1)]
c = ns.certify(u,1,[0,1,2])
assert ns.verify(u,1,[0,1,2],c)
assert c["criterion"]["status"] == "critical_small_data"
s = ns.scaling(u,10**8,[-1,0,1,2])
assert ns.verify_scaling(u,10**8,[-1,0,1,2],s)
```

Work on the three-dimensional torus with unforced real divergence-free
mean-zero velocity and positive rational viscosity nu. Initial data
are finite Gaussian-rational Fourier sums in the same representation
as GALERKIN_CONTINUUM.md. Define, for integer s,

    X_s(u) = sum_(k != 0) |k|_1^s sum_i (|Re u_ki|+|Im u_ki|).

These homogeneous norms differ from the earlier inhomogeneous
Wiener norms. Integer spatial dilation d maps Fourier coefficient
u_k to d*u_k at frequency d*k, corresponding to u_d(t,x) =
d*u(d^2*t,d*x). Thus X_s(u_d)=d^(s+1)X_s(u). In particular X_-1
is unchanged, whereas X_0 can grow arbitrarily. The scaling
certificate checks the exact identity for each requested integer
order. It does not infer a property from finite frequency samples.

## Critical dissipation and uniform Galerkin estimates

Let a=X_-1, z=X_0, b=X_1. By the Leray projection estimate
in GALERKIN_CONTINUUM.md, the projected divergence-form quadratic
term has X_-1 norm at most 3*z^2. The factor |k|_1 from the
output divergence cancels its inverse in X_-1. Cauchy–Schwarz
on the nonnegative coefficient masses gives z^2<=a*b.
The diffusion multiplier satisfies |k|_2^2>=|k|_1^2/3.

For every symmetric cubic Galerkin truncation the componentwise
absolute values are locally absolutely continuous. At almost
every time the derivative of a nonzero scalar coefficient's
absolute value obeys the dissipative inequality, which also holds
a.e. at its zeros. Summation therefore gives

    a' + (nu/3)*b <= 3*z^2 <= 3*a*b.

If the full initial critical norm M satisfies M<nu/9, all projected
initial norms are <=M. To justify the barrier, first choose any
M' strictly between M and nu/9. While a<=M', its derivative is
nonpositive; continuity prevents reaching M'. Hence a<=M
throughout each Galerkin trajectory. Define delta=nu/3-3*M>0.
Integration gives uniformly in cutoff and time

    a(t) + delta*integral_0^t b <= M,
    integral_0^t z^2 <= M^2/delta.

The certificate records the strict margin and both rational
integral majorants. At equality or above the threshold the
result is inconclusive. An unsuccessful sufficient test is not
evidence of a singularity. The instantaneous diagnostic separately
computes the full projected convolution for a single field and
checks the critical inequality and exact diffusive term.

## Higher-order estimates and the continuum argument

For any nonnegative integer m, the convolution and
(|p|_1+|q|_1)^(m+1)<=2^m*(|p|_1^(m+1)+|q|_1^(m+1))
give the Galerkin differential inequality

    X_m' + (nu/3)*X_(m+2) <= C_m X_0 X_(m+1),
    C_m = 3*2^(m+1).

Cauchy–Schwarz gives X_(m+1)^2<=X_m X_(m+2).
Young's inequality then yields

    X_m' + (nu/6)*X_(m+2) <= (3*C_m^2/(2*nu))*X_0^2*X_m.

Gronwall gives X_m(t)<=X_m(0)*exp(G_m), with
G_m=(3*C_m^2/(2*nu))*M^2/delta. The certificate stores G_m
and the integer ceil(2*G_m), so exp(G_m)<=2^ceil(2*G_m).
It does not allocate the potentially enormous power of two.
All higher initial norms are finite because the represented
initial data have finite Fourier support. Each fixed Galerkin
ODE therefore continues globally: its finite-dimensional
coefficient norm stays bounded on every finite time interval.

For the continuum implication, fix a finite horizon and an
arbitrary nonnegative order m. The uniform bound at order m+1
controls the X_m tails, while the equations and bounds at orders
0 and 2 bound each fixed Fourier coefficient's time derivative.
Arzela–Ascoli on individual coefficients, a countable diagonal
subsequence, and the tail estimate give strong convergence in
C([0,T],X_m). Diagonalization over integer horizons and orders
produces a compatible global limit. The convolution is continuous
in these norms, and the higher-order estimates give convergence
of the differentiated terms in each fixed lower norm. Passing
through the time-integrated projected equations gives the
Navier–Stokes solution with the original data; higher-order
bounds yield spatial smoothness and the equation gives temporal
regularity. Standard smooth-solution energy uniqueness follows
by the difference equation and the bounded velocity gradient
on each finite time interval. The pressure is recovered using
the complementary Leray projection. Nonnegativity and passage
on finite mode sums preserve the integral bounds in the limit.

This is a documented sufficient small-data argument for all
represented initial data meeting the strict critical condition,
not a new mathematical theorem or a general compactness
algorithm. Python evaluates the constants; it neither constructs
the infinite subsequence nor formalizes the above passage in Lean.

## Regularity-related time integrals

The velocity supremum is bounded by X_0 and the vorticity
supremum by X_1 (using component l1 norms). Consequently the
critical bounds control the square of the L2_t L-infinity_x
velocity norm and the L1_t L-infinity_x vorticity integral.
These quantities are relevant respectively to the endpoint
velocity-space Prodi–Serrin criterion and vorticity-based
continuation criteria. The module does not formalize those
general criteria or apply them outside a verified interval.

```python
from mathos.research import navier_stokes_continuation as cont
chain = cont.chain(u,1,1,[])
w = ns.continuation_integrals(u,1,1,[],chain)
assert ns.verify_continuation_integrals(u,1,1,[],chain,w)
```

For a replayed finite continuation chain, every successful slab
of length T with certified uniform inhomogeneous Wiener bound U
contributes T*U^2 to the velocity integral upper bound and, for
order at least one, T*U to the vorticity integral upper bound.
Failed slabs contribute nothing and do not advance the time
horizon. The vorticity bound is absent at order zero. These
estimates cannot predict blowup beyond the certified prefix.

## Verification and scope

```sh
python -m unittest discover -s tests -p 'test_navier_stokes_critical.py' -v
# From the pinned Mathlib checkout:
lake env lean /path/to/MathOS/formal/NSCritical.lean
```

The tests cover frequency dilation by 10^8, strict threshold
behavior, nontrivial nonlinear interactions, tampering,
failed continuation prefixes and order-1000 symbolic Gronwall
exponents. Four separate Lean contracts cover frequency
diffusion, critical absorption, Young's inequality and scaling.
They do not refine the full Fourier, compactness, Gronwall or PDE
arguments. CI must confirm execution. There is no fixed
application-level order or frequency ceiling; rational bit growth
and finite resources remain real limitations.

General large-data estimates, nonperiodic settings, arbitrary
rough initial data, quantitative compactness extraction, formal
Prodi–Serrin or vorticity continuation theorems, and end-to-end
Lean refinement remain outstanding. No Millennium Prize solution
is claimed.
