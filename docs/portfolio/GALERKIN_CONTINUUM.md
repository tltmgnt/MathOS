# Quantitative Galerkin-to-continuum Navier–Stokes certificates

This milestone upgrades the instantaneous finite Fourier diagnostics in
navier_stokes_engine.py to a local-in-time, infinite-space a posteriori
criterion and a uniform convergence rate for exact cubic Galerkin
solutions of the unforced incompressible three-dimensional periodic
Navier–Stokes equations. These are sufficient conditions, not a solution
of the global regularity problem.

## Input and full residual

```python
from mathos.research import navier_stokes_continuum as ns

initial = [
    {"k":[-1,0,0],"j":0,"u":[[0,0],["1/100",0],[0,0]]},
    {"k":[1,0,0],"j":0,"u":[[0,0],["1/100",0],[0,0]]},
]
v = ns.taylor(initial,1,2)
parameters = (1,"1/16","1/100","3/2",2)
c = ns.certify(initial,v,*parameters)
assert c["status"] == "local_mild_solution"
assert ns.verify(initial,v,*parameters,c)
w = ns.convergence(initial,v,*parameters,c,8,lower_order=0)
assert ns.verify_convergence(initial,v,*parameters,c,8,0,w)
```

The domain is the torus of period 2*pi in each coordinate. A row
specifies a signed integer frequency k, nonnegative time degree j,
and three Gaussian rational Fourier coefficients of t^j exp(i k.x).
Input initial data have degree zero. All coefficients satisfy the
reality condition and divergence-free constraint exactly. The
Taylor constructor can use full convolution or a cubic spectral
projection; it constructs formal Taylor coefficients, not exact
trajectories. The full differential residual of any approximation v
is computed as

    r = v_t - nu Delta v + P div(v tensor v),

where P is the Leray projection. All nonlinear frequency and time
degree contributions are retained, including those outside the
approximation or Galerkin support. No discarded residual is silently
omitted. A positive viscosity is required.

## Local infinite-dimensional solution

For a complex coefficient use |Re z|+|Im z|, summed over the three
components. For a nonnegative integer s, let X_s be the real
divergence-free weighted Wiener space with norm

    ||u||_s = sum_k (1+|k|_1)^s sum_i (|Re u_ki|+|Im u_ki|).

This is a closed subspace of a complete weighted l1 space.
The weight is submultiplicative, complex l1 is submultiplicative
under multiplication, and the heat semigroup is contractive.
The Leray matrix has induced component l1 norm at most 3: for
k != 0, the rank-one matrix kk^T/|k|_2^2 has column sum at most
sqrt(3), so the triangle bound is at most 1+sqrt(3) < 3.
At k=0 the projection is the identity and divergence is zero.
The Fourier divergence multiplier in the bilinear expression
is bounded by |k|_2 times the product of the input coefficient
norms. The solenoidal condition lets us use the total output
frequency k rather than the differentiated input frequency.

For t>0,

    |k|_2 exp(-nu |k|_2^2 t) <= 1/sqrt(nu t).

Integration in time and the projection bound give a bilinear
Duhamel map with norm at most H ||a|| ||b|| on C([0,T],X_s),
where the supplied positive rational H satisfies H^2 nu >= 36 T.
The singular bound is integrable, and the mild map is continuous
in this path norm by the strongly continuous heat semigroup and
dominated integral estimates. All of these analytic facts are
documented mathematical dependencies, not implemented Lean proofs.

The exact rational coefficient majorants V and E bound v and
its full residual, uniformly on [0,T]. Let I be the initial
mismatch and D=I+T E. Duhamel's identity for the finite smooth
approximation bounds its mild defect by D. With a positive
radius R the checker requires

    D + H (2 V + R) R <= R,
    q = 2 H (V + R) < 1.

Banach's fixed-point theorem on the closed radius-R ball about
v then supplies a unique mild solution in that ball, with error
at most R and norm at most V+R. This covers the entire infinite
Wiener space, not just the modes in v. The mild formulation
implies the projected PDE distributionally, using the heat
semigroup identity; pressure can be recovered distributionally
from the complementary Leray projection. No separate general
energy-inequality weak-solution certificate is asserted. Failure
of these sufficient inequalities is inconclusive, not evidence
of blowup or nonexistence.

## Exact Galerkin-to-continuum rate

Let P_N retain the cube |k|_infinity <= N. The cutoff must
contain the support of the approximation v, but need not contain
all the initial data. The exact Galerkin trajectory starts at
P_N u0. Its mild map is P_N applied to the full map, since
projection commutes with the heat semigroup. Projection is a
contraction and P_N v=v. Hence the same radius and Lipschitz
bounds hold on the projected ball. This gives the unique
Galerkin solution in that ball on the same horizon, uniformly
for every admissible N, without solving any Galerkin ODE
numerically. The finite-dimensional mild solution satisfies the
corresponding projected ODE.

For a strictly smaller nonnegative integer weight order r<s,
the tail of the exact continuum solution u in the weaker norm
is bounded by (V+R)/(N+2)^(s-r). Both u and the Galerkin
solution u_N have lower-order norms at most V+R. The same
bilinear estimate therefore yields

    ||u-u_N||_C X_r <= ||(1-P_N)u||_C X_r + q ||u-u_N||_C X_r,

so

    ||u-u_N||_C X_r <= (V+R)/((1-q)(N+2)^(s-r)).

This is strong convergence on the full common time interval,
including the initial endpoint. In particular the lower-order
norm controls uniform spatial velocity error, and the quadratic
products converge in the corresponding Wiener algebra.
Distributional residual limits follow by testing derivatives
against smooth compactly time-supported periodic tests, rather
than assuming convergence of differentiated coefficients.
This argument uses contraction stability and explicit tails,
not a general compactness-based weak subsequence extraction.

```python
modulus = ns.convergence_modulus(initial,v,*parameters,c,"1/1000000")
assert ns.verify_modulus(initial,v,*parameters,c,"1/1000000",0,modulus)
```

The cutoff search doubles and bisects the exact rational bound,
without materializing a Fourier cube. It returns the smallest
admissible cutoff satisfying that particular strict bound, not
necessarily the smallest cutoff for the actual solution error.
A very large symbolic cutoff does not mean a numerical solution
with that many modes has been computed.

## Assurance and scope

The numeric verifier reconstructs the exact residual and
inequalities from the externally supplied inputs, with canonical
packed rationals. The formal file GalerkinContinuum.lean gives
five separate Mathlib contracts for the scalar weight inequality,
contraction comparison, finite weighted tails, the squared
smoothing condition and invariant-ball algebra. These are not
a Lean refinement of the semigroup or PDE argument.

```sh
python -m unittest discover -s tests -p 'test_navier_stokes_continuum.py' -v
# In the pinned Mathlib checkout:
lake env lean /path/to/MathOS/formal/GalerkinContinuum.lean
```

Regression fixtures include shear flow, nonzero nonlinear
off-support interactions, malformed or non-solenoidal data,
strict contraction failure, projection of initial data, large
symbolic cutoff moduli, a degree-70 Taylor approximation and a
frequency of 10^8. No fixed application-level cutoff, degree,
weight-order or precision ceiling is imposed. Exact convolution,
integer bit growth and finite machine resources still matter.
The chosen norm and contraction bounds can be conservative.
The method is local, periodic, unforced, and restricted to
finite Fourier initial data and time-polynomial approximations.
Global continuation, unrestricted initial data, R^3 boundary
conditions, general Leray-Hopf weak solutions, nonlinear
compactness, singularity exclusion and end-to-end formal
refinement remain outstanding. No Millennium Prize solution
or general regularity theorem is claimed.
