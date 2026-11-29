# Pressure decomposition, interior energy and excess decay

This module extends the localized polynomial and partial regularity
engines. It provides exact Poisson decomposition, spatial harmonic
pressure oscillation bounds, a residual-aware interior energy estimate,
and a reusable conditional all-level excess recurrence. These are not
a proof of the general Navier–Stokes epsilon-regularity theorem.

## Exact pressure Poisson decomposition

For a smooth divergence-free velocity v define

    f = - sum_(i,j) (partial_i v_j)(partial_j v_i).

The full momentum residual R satisfies div R = Delta p - f.
The code constructs a polynomial particular solution a of Delta a=f.
Let J denote twice integrating in the first spatial coordinate,
with both integration constants zero, and let L be the Laplacian
in the other two spatial coordinates. Then

    a = sum_(n>=0) (-J L)^n J f.

This series terminates because each application reduces total degree
in the other two spatial coordinates by two. The checker recomputes
Delta a, the remainder h=p-a, and the identity Delta h=div R.
A harmonic remainder means Delta h=0 identically; it does not
imply the full momentum residual vanishes. The particular solution
is not the boundary-value solution or a whole-space Riesz transform.

```python
from mathos.research import navier_stokes_pressure_decay as d
u = [[{"powers":[0,1,0,0],"coefficient":1}],
     [{"powers":[0,0,1,0],"coefficient":-1}],[]]
p = [{"powers":[0,2,0,0],"coefficient":-1}]
w = d.decompose(u,p,1)
assert w["status"] == "harmonic_remainder"
assert d.verify_decomposition(u,p,1,w)
```

On the normalized unit parabolic cube, let S be the sum of absolute
coefficients of the spatially nonconstant monomials in h. On each
centered backward cube of radius rho<=1, these terms are bounded by
rho*S. Subtraction of the spatial mean at each time bounds the
fluctuation by 2*rho*S, hence the mean squared fluctuation by
4*rho^2*S^2. harmonic_decay also computes the exact mean squared
fluctuation on the requested smaller cube. The upper estimate holds
at all smaller radii with their respective radius factors. This
coefficient estimate is valid for polynomials; it is not a general
harmonic interior Lp theorem or an estimate of the particular pressure
in terms of rough velocity data.

## Residual-aware interior energy bound

Normalize viscosity, radius and center as in NS_PARTIAL_REGULARITY.md.
Write e=|v|^2/2, R for the full momentum residual, and p for pressure
after subtracting its spatial cube mean. Let phi be the product of
(1-y_i^2)^2 on the unit cube. Use the time cutoff chi=2(s+1) on
[-1,-1/2] and chi=1 on [-1/2,0]. On the box,

    |Delta phi| <= 24, |grad phi| <= 12, 0 <= chi <= 1,
    |chi'| <= 2 almost everywhere.

The local energy identity with chi*phi gives at every ending time
the weighted kinetic energy plus weighted integrated dissipation
bounded by

    B = 13 I2 + 6 C + 12 sqrt(P2 I2) + sqrt(R2 I2),

where I2 is the outer squared-velocity integral, C an upper bound
for the *cube* cubic-velocity integral obtained from I2 and I4,
P2 the squared gauged-pressure integral, and R2 the squared-residual
integral. Square roots are rounded outward by exact dyadic arithmetic.
The bound uses absolute values of the pressure work, cutoff terms
and residual work, so nonzero residuals are not ignored.

On the half-radius cube phi >= w=(3/4)^6, and chi=1 throughout its
backward time interval [-1/4,0]. The normalized inner quantities
A and E (normalizing again to radius one) satisfy

    A <= 4 B/w, E <= 2 B/w, A+E <= 6 B/w.

The factor two in each comes from dividing physical unit-viscosity
energy and gradient-energy integral by the inner radius 1/2.
The separate A and E estimates follow by taking the supremum
over ending times and the full inner dissipation integral,
respectively. This is a conservative interior estimate, not a
strict contraction or an epsilon-regularity result for weak fields.

```python
w = d.interior_energy(u,p,1,1,[0,0,0,0])
assert d.verify_interior_energy(u,p,1,1,[0,0,0,0],64,w)
```

## Conditional all-scale decay

For nonnegative excess values E_j assume

    E_0 <= M, E_(j+1) <= q E_j + F a^j,

where a=2^(-p), 0<=q<a and M,F>=0. With K=M+F/(a-q),
q K+F<=a K and induction gives E_j<=K a^j. The same
statement is proved for an arbitrary sequence in the scoped
Lean theorem decay_all. The radius ratio is 2^(-k) with k>=1,
1<=p<2k, so the corresponding squared mean oscillation exponent
is 2 alpha=p/k. The envelope K and dyadic exponents are stored
symbolically: even a level of 10^80 does not allocate a number
with 10^80 bits or enumerate the levels.

```python
w = d.iteration(2,"1/8",3,2,2,10**80)
assert d.verify_iteration(2,"1/8",3,2,2,10**80,w)
```

The recurrence is an explicit unverified hypothesis for any PDE
application. For a Campanato-to-Holder conclusion one must establish
that E_j controls the appropriate mean oscillation, with uniform
bounds at all relevant centers and all scales (and the hypotheses
of the parabolic Campanato embedding). A single centered sequence
or finite collection of measured inequalities does not prove
Holder regularity. The code does not derive the nonlinear excess
recurrence from a small initial concentration.

For the represented smooth polynomials alone, polynomial_campanato
does establish uniform mean squared oscillation estimates on every
backward cube cylinder contained in the normalized outer box.
A monomial with exponents (t,x,y,z) and coefficient c contributes
at most |c|*(t+2*(x+y+z))*rho to oscillation between any two points
in such a cylinder of radius rho<=1. This follows from coordinate
derivative bounds and the time diameter rho^2. Summing over velocity
components (and separately over gauged pressure) gives explicit
oscillation factors and squared mean oscillation bounds proportional
to rho^2. This estimate uses the exact smooth representation, not
a weak-solution regularity theorem.

## Verification boundary

```sh
python -m unittest discover -s tests -p 'test_navier_stokes_pressure_decay.py' -v
# From the pinned Mathlib checkout:
lake env lean /path/to/MathOS/formal/NSPressureDecay.lean
```

Five regression cases cover Poisson reconstruction, nonharmonic
defects, degree-70 right-inverse construction, pressure gauge and
harmonic oscillations, residual-aware interior energy, all-center
polynomial oscillations, symbolic iteration at level 10^80, and
invalid or tampered inputs. Five scoped Mathlib contracts cover
pressure splitting, cutoff comparison, one-step and all-level
scalar decay, and parabolic time diameter. CI must confirm execution.

There is no fixed application-level degree, number of iterations
or precision ceiling; coefficient growth, exact arithmetic and
finite resources remain. The Poisson inverse and polynomial
integration are not fully kernel refined. General singular-integral
pressure estimates, nonlinear excess contraction for suitable weak
solutions, Campanato embedding, quantitative epsilon regularity,
and arbitrary-data global regularity remain outstanding.
No Millennium Prize solution is claimed.
