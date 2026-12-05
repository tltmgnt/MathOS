# Suitable weak solution research: weighted local energy and limit passage

This milestone extends the compactness and nonlocal pressure engines
with exact weighted local energy accounting, explicit Galerkin leakage,
weighted dissipation dual witnesses and quantitative nonlinear flux
comparisons. It does not establish general suitability of Galerkin
limits or solve arbitrary-data regularity.

## Weighted local energy

All spatial integrals below use normalized measure on the period-2*pi
torus. Velocity is a real solenoidal Fourier-time polynomial in the
representation of GALERKIN_CONTINUUM.md. A scalar Fourier-time
polynomial chi is real by conjugate symmetry, and phi=chi^2 is
nonnegative everywhere. This parametrization guarantees the sign of
the test without sampling. It is a periodic smooth test class, not
a compactly supported Euclidean cutoff representation.

The zero-mean pressure p is reconstructed by the full tensor double
Riesz multiplier of NS_NONLOCAL_PRESSURE.md. Let r be the full
momentum residual, including the pressure gradient, equivalently
the projected residual for these solenoidal fields. Write e=|v|^2/2.
Exact integration on [0,T] yields

    integral phi(T)e(T) - integral phi(0)e(0)
      + nu integral phi |grad v|^2
      = integral e (partial_t phi + nu Delta phi)
        + integral (e+p) v dot grad phi
        + integral phi v dot r.

The checker uses complete sparse convolution and exact integration
of the zero-frequency time polynomials. It retains endpoint terms,
checks nonnegativity of weighted kinetic energy and dissipation,
and requires the balance defect to equal residual work. A nonzero
residual is not a local energy inequality for a solution.

```python
from mathos.research import navier_stokes_suitable_energy as s
u = [{"k":[k,0,0],"j":0,"u":[[0,0],[1,0],[0,0]]}
     for k in (-1,1)]
chi = [{"k":[0,0,0],"j":0,"a":[1,0]}]
c = s.local_energy(u,chi,1,1,1)
assert s.verify_local_energy(u,chi,1,1,1,c)
```

## Galerkin defect accounting

If a cube cutoff N is supplied, the velocity must have support
within that cube. The checker splits r into P_N r and Q_N r,
where Q_N=1-P_N. It computes both weighted works independently.
Only an identically zero resolved residual qualifies the represented
polynomial as an exact Galerkin trajectory on the interval.
In that case the remaining residual is the discarded projected
nonlinearity. It does not vanish merely because the global energy
identity holds. Orthogonality and Cauchy-Schwarz give

    |integral phi v dot Q_N r|^2
       <= ||Q_N(phi v)||_L2^2 ||Q_N r||_L2^2.

The certificate records the exact work and both factors. In particular,
for a constant spatial weight, Q_N(phi v)=0. Nonconstant weights
can produce leakage even when v has no modes outside the cube.
No frequency ceiling or cube allocation is imposed. The estimate
does not assert the product tends to zero for arbitrary energy-class
Galerkin sequences. A proof of vanishing local defects needs additional
control or a different approximation construction.

## Weighted lower semicontinuity

For a fixed real solenoidal polynomial test z, the pointwise square
identity gives

    integral phi |grad v|^2
      >= 2 integral phi grad v : grad z
         - integral phi |grad z|^2.

The verifier computes the lower bound and the exact nonnegative
difference integral phi |grad(v-z)|^2. Under weak gradient convergence,
the right-hand side passes to the limit for a fixed bounded weight
and test. Density of smooth solenoidal fields in the relevant periodic
energy space permits taking the supremum of such dual tests for a
solenoidal limit. This yields the usual weighted lower semicontinuity
argument; the checker does not extract a weak limit or infer it from a
finite list of computed values.

```python
w = s.dissipation_minorant(u,u,chi,1)
assert s.verify_minorant(u,u,chi,1,w)
```

## From energy bounds to strong cubic convergence

Suppose two fields each have spacetime integral of |u|^(10/3) at
most B, and the squared L2 distance is D. The triangle inequality
and convexity give integral |u-v|^(10/3) <= 16 B (a deliberately
conservative rational constant). Holder interpolation, with
|d|^3=(|d|^2)^(1/4)(|d|^(10/3))^(3/4), gives

    integral |u-v|^3 <= D^(1/4) (16 B)^(3/4).

The routine cubic_interpolation computes an exact outward dyadic
fourth-root bound. B and D are input hypotheses, not claims verified
for an unknown family. In three dimensions the energy-space
interpolation and Sobolev embedding give a uniform spacetime L^(10/3)
bound for a family bounded in L-infinity_t L2_x and L2_t H1_x:
the integral is bounded by a Sobolev constant times
(sup ||u||_2^2)^(2/3) integral ||u||_H1^2. This is the standard
bridge from strong L2 convergence to strong L3. The Sobolev
embedding itself is not certified by this module.

```python
c = s.cubic_interpolation("1/4096",1,64)
assert s.verify_interpolation("1/4096",1,64,c)
```

## Pairwise pressure and cubic flux

For represented smooth fields u and v and a common weight, set
G to a Fourier absolute-sum upper bound for |grad phi|. Then

    |integral (|u|^2 u - |v|^2 v) dot grad phi / 2|
      <= G/2 (||u||_4^2 + ||v||_4^2 + ||u||_4||v||_4)
         ||u-v||_2.

All norms in this display are spacetime norms. The checker obtains
the fourth moments by exact polynomial convolution. For pressure,
split p(u)u-p(v)v=p(u)(u-v)+(p(u)-p(v))v. The resulting flux error
is bounded by

    G ||p(u)||_2 ||u-v||_2
      + ||p(u)-p(v)||_(L2_t H^-2_x)
        ||v dot grad phi||_(L2_t H^2_x).

The second term uses the exact rational negative Sobolev machinery
from NS_WEAK_COMPACTNESS.md. Outward square roots are used throughout.
The signed flux differences themselves are also computed and checked
against the bounds. This is a quantitative smooth-comparator result;
the H^2 test norm need not stay bounded for a rough moving comparator.

## Conditional passage to a suitable limit

For a sequence of approximate solutions on a finite horizon, a
sufficient interior local-energy passage argument would require:

- Strong spacetime L2 convergence and uniform energy-class bounds,
  yielding strong L3 convergence by the preceding interpolation.
- A pressure bounded and converging weakly in spacetime L^(3/2),
  in a compatible gauge. The strong L3 velocity then allows the
  pressure-velocity pairing against a fixed smooth cutoff to pass.
- An approximation local energy inequality for each nonnegative
  test with a defect whose positive part tends to zero.
- Weak convergence of gradients in L2, giving the weighted lower
  semicontinuity above.

For time-compact tests the endpoint terms vanish. The linear
energy terms pass by strong L2 convergence, the cubic flux by
strong L3 convergence, and the pressure flux by weak-strong
duality. Lower semicontinuity of dissipation then gives the local
energy inequality of the limit. Together with the distributional
momentum equation and the usual energy/pressure integrability
requirements this is the suitability passage argument. It is
conditional: the missing hypotheses are not established merely by
finite polynomial certificates. In particular, the existing L2
pressure multiplier theorem alone does not supply the required
pressure bound from energy-class velocity; one needs the relevant
Lp singular-integral estimate. Nor does the global Galerkin
energy identity imply the required localized defect condition.
The arithmetic contracts do not formalize the functional-analytic
limit passage.

## Verification

```sh
python -m unittest discover -s tests -p 'test_navier_stokes_suitable_energy.py' -v
# In the pinned Mathlib checkout:
lake env lean /path/to/MathOS/formal/NSSuitableEnergy.lean
```

Six regression tests cover global and local weights, nonzero
resolved and discarded residuals, exact weighted dissipation
minorants, 500-bit outward interpolation, pairwise pressure and
cubic flux stability, sparse frequency 10^80, invalid inputs
and tampering. Five scoped Lean contracts cover scalar and
finite-sum weighted dual minorants, residual splitting,
fourth-power comparison and inequality passage bookkeeping.
CI execution is required. The corrected absolute-value tokenization
in NSNonlocalPressure.lean is included in this branch.

There is no fixed application-level frequency, polynomial degree,
precision or test-count ceiling. Full convolution and exact
arithmetic still consume finite resources. General Lp pressure
control, vanishing Galerkin defects at energy regularity, a complete
suitable weak solution construction, general epsilon regularity and
end-to-end kernel refinement remain outstanding. No Millennium
Prize solution is claimed.
