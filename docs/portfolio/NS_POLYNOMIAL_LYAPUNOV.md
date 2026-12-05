# Polynomial Lyapunov and rational sum-of-squares discovery

This milestone extends NS_LYAPUNOV.md from quadratic fluctuation
metrics to general rational polynomial functionals on a replayed finite
invariant Fourier span. It verifies global and sublevel dissipation
inequalities using exact sum-of-squares (SOS) identities and uses
their budgets for the earlier critical perturbation criterion.

## Exact polynomial and SOS representation

A polynomial in n real coordinates is a sparse list of records
{"powers":[nonnegative integer exponents],"coefficient":"rational"}.
Duplicate monomials and malformed dimensions are rejected.
Addition, convolution multiplication, integer powers, differentiation
and evaluation use exact rationals. There is no floating point
or polynomial-degree ceiling.

An SOS witness is a list of records
{"weight":"nonnegative rational","polynomial":[terms]}.
The checker expands sum_i weight_i * polynomial_i^2 and compares
every coefficient with the target. Nonnegative rational weights
need not be rational squares. A failed identity is inconclusive,
not a counterexample to nonnegativity.

For a general supplied monomial list z, gram_certificate checks
p=z^T G z, symmetry of the rational matrix G and its exact LDL
positive semidefinite factorization. gram_squares converts a
successful Gram certificate to the weighted-square representation
and rechecks the identity.

gram_search constructs the linear system for coefficient matching
of the independent entries of a symmetric Gram matrix and reduces
it over the rationals. Inconsistent equations refute representability
on that particular monomial list. Otherwise the free coordinates
are enumerated by a common positive denominator and a bounded
integer numerator tuple on successive height shells. The zero
free assignment is tried first. Every rational free assignment
has a finite height, so every rational Gram solution is eventually
tested if search continues. The stream stops at a verified PSD
solution, an inconsistent coefficient identity, or the sole affine
solution when there are no free variables. Failure of a PSD test
does not prove that the polynomial is negative. Irrational-only
Gram feasibility and nonexistence of a rational PSD solution in a
positive-dimensional affine family need not terminate.

```python
from mathos.research import navier_stokes_polynomial_lyapunov as p
f = [{"powers":[0],"coefficient":"1"},
     {"powers":[2],"coefficient":"4"},
     {"powers":[4],"coefficient":"1"}]
for c in p.gram_search(f,1,[[0],[1],[2]]):
    if c["status"] == "sos_verified":
        break
```

The first zero-free-coordinate assignment in this example is
indefinite. Rational refinement recovers a PSD matrix with exactly
the requested coefficients. No numerical SDP solver is assumed.

## Polynomial derivative and invariant regions

The full invariant-subspace checker reconstructs the exact coordinate
ODE F(x)=Lx+sum_(i<=j) N_ij x_i x_j and initial coordinates x0.
For nonnegative integer order s let D(x) be the squared homogeneous
Sobolev fluctuation seminorm of order s+1. It is a PSD quadratic
form; mean modes contribute zero.

For a candidate V, a positive rational dissipation rate c and an
optional sublevel R>=0, certify exact identities

    V = P,
    -grad(V) dot F - c D = S0 + S1 (R-V),

where P,S0,S1 are SOS. Omit the last term for a global certificate.
The initial point must satisfy V(x0)<=R for a sublevel certificate.
The derivative is computed symbolically over all coordinates,
including every quadratic coupling from the full closure certificate.

The local inequality holds on the sublevel. More strongly, the
identity gives V' <= S1(x)(V-R) everywhere because D and S0 are
nonnegative. On every finite horizon the already globally defined
invariant ODE trajectory has a continuous S1(x(t)); multiplication
by the scalar integrating factor proves V(t)<=R from V(0)<=R,
even at equality on the boundary. This avoids an invalid inference
from a merely nonpositive derivative at a boundary point. The
global reference existence itself is inherited from the full energy
Gram argument of NS_INTERACTION_GEOMETRY.md; no coercivity of V
on mean coordinates is assumed.

Now V is nonnegative and V'+cD<=0 along the trajectory, hence

    integral_0^infinity D <= V(x0)/c.

With S the finite union of nonzero basis frequencies and
C_s=sum_(k in S)|k|^(-2s-2), weighted Cauchy-Schwarz gives
the rational reference budget J<=C_s V(x0)/c for the time integral
of the squared Y0 fluctuation mass. This is an analytic consequence
of the checked polynomial identity and the documented global ODE
argument. The certificate does not construct the infinite trajectory.

## Automated functional construction and refutation

Given a successful quadratic metric E_s and dissipation D_s from
NS_LYAPUNOV.md, synthesize

    V=E_s+w E_s^m,   w>=0, integer m>=1.

The exact LDL decomposition of E_s and D_s supplies weighted
squares. Products of SOS expressions are SOS by distributivity.
The checker constructs the positivity and dissipation witnesses:

    -L_F V - 2 nu D_s = 2 nu w m D_s E_s^(m-1).

It independently rechecks the full symbolic derivative identity.
The fair diagonal discover stream enumerates all nonnegative
Sobolev orders and positive composition powers. There is no
fixed degree ceiling. This particular constructive family is
derived from existing quadratic metrics and does not guarantee
a tighter mass budget or discover all possible Lyapunov functions.
The general certificate and Gram search also accept unrelated
user-proposed polynomials and monomial bases.

A separate counterexamples stream enumerates rational coordinate
points by height. It reports an exact negative functional value
or a negative dissipation gap at a point in the requested sublevel.
Every strict violation on an open set has a rational witness,
but some boundary-only violations may not. Unresolved finite
prefixes do not establish positivity. The refutation applies to
the proposed inequality, not to fluid regularity. This is an
explicit candidate-verification/refutation toolkit, not a complete
automatic counterexample-guided optimizer for all polynomials.

## Global perturbation integration

The perturbation entry point uses the independently recomputed
polynomial reference budget in the existing mean-matched
Euclidean Fourier perturbation barrier:

    M * 2^ceil(4 J/(nu-Rp)) < Rp,  0<Rp<nu,

where Rp is a perturbation radius distinct from the Lyapunov
sublevel R, and M is the outward initial critical distance.
The checker retains symbolic exponents, integrated perturbation
bounds and higher-order estimates. The documented Galerkin,
Gronwall and continuum arguments of NS_LYAPUNOV.md apply with
the polynomial budget. Failed identities or unsuccessful barriers
remain inconclusive. The entire analytic implication is not
kernel refined.

```python
b = [[{"k":[k,0,0],"j":0,"u":[[0,0],[1,0],[0,0]]}
      for k in (-1,1)]]
v = [{"k":[k,0,0],"j":0,"u":[[0,0],["1/2",0],[0,0]]}
     for k in (-1,1)]
c = p.synthesize(b,v,1,0,3)
assert p.verify_synthesis(b,v,1,0,3,1,c)
```

## Assurance

```sh
python -m unittest discover -s tests -p 'test_navier_stokes_polynomial_lyapunov.py' -v
# From the pinned Mathlib checkout:
lake env lean /path/to/MathOS/formal/NSPolynomialLyapunov.lean
```

Seven regression cases cover sparse high-degree calculus, a
nontrivial rational Gram search, Gram-to-square conversion,
nonzero SOS sublevel multipliers, a nonlinear invariant reference,
polynomial-based global perturbation, rational counterexamples,
degree 600, frequency 10^80, invalid inputs and tampering.
Six scoped Lean contracts cover weighted squares, arbitrary finite
SOS positivity, products, sublevel dissipation, boundary comparison
and integrated scalar budgets. CI confirmation is required.

No fixed application-level polynomial degree, monomial count,
Gram search height or coordinate dimension ceiling is imposed.
Expansion, dense Gram matrices, Python integer representation,
memory and time consume finite resources. The solver is not a
complete decision procedure for nonnegativity or rational SOS
feasibility. General polynomial synthesis beyond the constructive
family, non-invariant reference dynamics, full formal refinement
and arbitrary-data Navier-Stokes regularity remain outstanding.
No Millennium Prize solution is claimed.
