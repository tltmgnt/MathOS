# Epsilon-regularity quantities and partial-regularity research

This milestone extends NS_LOCALIZED.md with exact dimensionless local
velocity, pressure and gradient-energy majorants and conditional
threshold comparison. It does not compute a universal epsilon or
prove an epsilon-regularity or singular-set theorem.

## Normalized local quantities

For viscosity nu>0, radius r>0 and center (t0,x0), normalize the
unforced incompressible equations to viscosity one:

    v(s,y) = (r/nu) u(t0+(r^2/nu)*s,x0+r*y)
    q(s,y) = (r/nu)^2 p(t0+(r^2/nu)*s,x0+r*y).

The computation uses the unit cube in space and [-1,0] in time.
The classical unit backward ball cylinder is contained in this box.
The spatial cube mean of q, a polynomial of time, is subtracted.
This is a pressure gauge change, which preserves the velocity
equation and local energy inequality for suitable solutions.
The pressure criterion used here is the uncentered L^(3/2) norm
criterion applied to the gauge-changed pressure, not a claim that
the cube mean equals the ball mean.

For the normalized velocity and pressure, define the nonnegative
ball-cylinder quantities

    A = sup_s integral_ball |v|^2
    E = integral_cylinder |grad v|^2
    C = integral_cylinder |v|^3
    D = integral_cylinder |q-g(s)|^(3/2).

The normalization includes the viscosity-dependent physical time
length r^2/nu. In physical coordinates the gradient-energy factor
is 1/(nu*r) and the cubic velocity and 3/2-power pressure factors
are 1/(nu^2*r^2). The corresponding kinetic-energy factor is
1/(nu^2*r). The quantities are invariant under the Euclidean
parabolic zoom of NS_LOCALIZED.md.

## Exact rational enclosures

The checker integrates polynomials exactly over the box, recording
I2 = integral |v|^2, I4 = integral |v|^4 and
P2 = integral |q-g|^2. Cauchy-Schwarz and Holder on the volume-eight
box give the conservative ball bounds

    C <= sqrt(I2*I4)
    D <= (8*P2^3)^(1/4).

Integer square roots with outward dyadic rounding produce rational
upper bounds without floating point. For the fourth root two
outward square roots are used. A is bounded by the sum of absolute
coefficients of the time polynomial for the spatial cube integral
of squared velocity, because |s|<=1. E is bounded by the exact
box integral of the squared gradient. The normalized PDE residual
is recomputed; an exact zero residual and the solenoidal polynomial
condition establish a smooth polynomial solution, not merely a
small residual.

```python
from mathos.research import navier_stokes_partial_regularity as ns

u = [[{"powers":[0,0,0,0],"coefficient":"1/8"}],[],[]]
center = [0,0,0,0]
c = ns.quantities(u,[],1,1,center,64)
assert ns.verify_quantities(u,[],1,1,center,64,c)
```

## Conditional epsilon comparison

The classical interior velocity-pressure epsilon criterion states
that a suitable weak solution of the viscosity-one unforced 3D
equations is regular in a smaller cylinder if the unit-cylinder
velocity L3 and pressure L^(3/2) quantities are sufficiently small.
A sufficiently small bound on C+D implies the norm formulation.
See Caffarelli, Kohn and Nirenberg, *Partial regularity of suitable
weak solutions of the Navier-Stokes equations* (1982), and the
criterion recalled in [The role of the pressure in the regularity
theory for the Navier-Stokes equations](https://www.sciencedirect.com/science/article/pii/S0022039623000621).

The caller supplies a positive rational epsilon and must establish
that it is valid for this normalized ball criterion. No built-in
numerical value is represented as a proven universal threshold.

```python
# This epsilon is illustrative, not a proven universal constant.
w = ns.threshold(u,[],1,1,center,"1/50")
assert ns.verify_threshold(u,[],1,1,center,"1/50",w)
assert w["status"] == "conditional_threshold_met"
```

A strict upper bound smaller than epsilon yields only a conditional
comparison. A polynomial with nonzero residual and no external
comparison is explicitly marked candidate_only_threshold_met when
its numerical inequality succeeds. That is not regularity evidence.
Equality or failure of a sufficient bound is inconclusive.

For a different unknown target solution, callers can optionally
supply dimensionless integral error bounds e_C for velocity L3
cubed and e_D for pressure L^(3/2) raised to 3/2 on the normalized
ball cylinder, with a compatible time-dependent pressure gauge.
The elementary inequalities (a+b)^3 <= 4*(a^3+b^3) and
(a+b)^(3/2) <= 2*(a^(3/2)+b^(3/2)) give

    C_target <= 4*(C_candidate_upper+e_C)
    D_target <= 2*(D_candidate_upper+e_D).

Both the suitability of the target and the comparison bounds are
explicit unverified premises. No residual-to-weak-solution
comparison estimate is inferred from these inputs.

## Concentration budgets and disjoint parabolic cells

For disjoint cylinders of common radius r and physical duration
r^2/nu, assume each selected cylinder has physical dissipation
integral at least epsilon*nu*r. If their total integral is at
most B, then their number is at most floor(B/(epsilon*nu*r)).
The exact budget helper verifies the integer bound; the premises
on masses and total remain external for arbitrary solutions.
For a represented polynomial, dissipation_cover checks an explicit
finite family of equal-size parabolic cubes for positive-volume
overlap and integrates the nonnegative squared gradient in each.
Touching boundaries are allowed. It compares the exact count of
cube masses above threshold with the budget bound. A cube mass is
not evidence that its inscribed ball also exceeds the threshold.

```python
w = ns.budget(1,1,"1/1000","1/1000")
assert ns.verify_budget(1,1,"1/1000","1/1000",w)
```

The Caffarelli-Kohn-Nirenberg partial regularity theorem gives
zero one-dimensional parabolic Hausdorff measure of the singular
set of suitable weak solutions under its hypotheses; see also
[Quantitative partial regularity of the Navier-Stokes equations
and applications](https://doi.org/10.1016/j.aim.2024.109654).
The finite disjoint equal-scale count is only a mass-accounting
ingredient. It neither establishes a dissipation concentration
criterion for singular points nor performs a Vitali covering
argument or a Hausdorff-dimension calculation. No singular points
are inferred by failing a sufficient regularity condition.

## Verification boundary

```sh
python -m unittest discover -s tests -p 'test_navier_stokes_partial_regularity.py' -v
# From the pinned Mathlib checkout:
lake env lean /path/to/MathOS/formal/NSPartialRegularity.lean
```

Six regression cases cover exact constants, gauge invariance,
outward roots, translated rational zoom covariance, viscosity
normalization, conditional comparison, failed thresholds,
disjoint mass counts, tampering, 500-bit precision and a degree-70
polynomial on radius 10^-40. The count can be symbolic beyond
10^200 without constructing the cells. Five separate Mathlib
contracts cover scalar root comparison, cubic comparison, cell
count inequalities, scaling and threshold transfer. They do not
formalize Holder integration, the full polynomial checker,
suitability, epsilon regularity, or partial regularity end to end.

No fixed application-level precision, degree, radius or count cap
is imposed. Rational bit growth and finite resources remain.
General weak solution enclosures, quantitative local energy decay,
an authenticated universal epsilon, pressure compactness,
covering and singular-set theorems and arbitrary-data global
regularity remain outstanding. No Millennium Prize solution is claimed.
