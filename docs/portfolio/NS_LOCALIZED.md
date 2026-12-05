# Euclidean local energy and backward self-similar profile diagnostics

This milestone moves beyond fixed-torus integer covering transformations.
It uses exact rational polynomials in real Euclidean spacetime, arbitrary
rational zoom factors and centers, pressure-aware localized energy
identities, and a restricted class of ancient self-similar profiles.

## Representation and localized balance

A polynomial is a sparse list of rows with four natural powers
(t,x,y,z) and exact rational coefficients. Velocity has three such
polynomials; pressure has one. The checker requires the polynomial
divergence to vanish identically. The residual is the full unprojected
expression

    r = u_t - nu Delta u + (u dot grad)u + grad p.

There is no periodic identification, boundary condition on the supplied
velocity, or assumption that a candidate solves the PDE. If the residual
vanishes identically, the polynomial is an exact smooth local solution.

On the cube [-R,R]^3 use the nonnegative spatial cutoff

    phi(x) = product_(i=1)^3 (1 - x_i^2/R^2)^2.

Its value and normal derivative vanish on all faces. With e=|u|^2/2
the local identity, integrated over [-T,0], is

    integral phi e at 0 - integral phi e at -T
       + nu integral phi |grad u|^2
      = nu integral e Delta phi
        + integral (e+p) u dot grad phi
        + integral phi u dot r.

Integration by parts is valid for smooth polynomials on the cube.
The boundary terms vanish by the cutoff and the divergence-free
condition. The checker integrates every monomial exactly over the
finite spacetime box. Pressure transport and residual work remain
explicit; the identity is not evidence of suitability or an energy
inequality for an arbitrary weak solution.

```python
from mathos.research import navier_stokes_localized as l

u = [[{"powers":[1,0,0,0],"coefficient":1}],[],[]]
p = [{"powers":[0,1,0,0],"coefficient":-1}]
c = l.localized(u,p,1,2,1)
assert c["status"] == "exact_local_solution"
assert l.verify_localized(u,p,1,2,1,c)
```

## Arbitrary rational Euclidean zoom

For positive rational d and rational center (t0,x0),

    u_d(t,x) = d u(t0+d^2 t,x0+d x)
    p_d(t,x) = d^2 p(t0+d^2 t,x0+d x).

Unlike the fixed-torus covering in NS_MULTISCALE.md, this
transformation maps the physical centered cube of radius R and
duration T to a rescaled cube of radius R/d and duration T/d^2.
The exact polynomial affine substitution uses binomial expansion.
The full residual is recomputed and compared with the transformed
residual d^3 r(t0+d^2 t,x0+d x). Under this change of variables
every local energy balance term scales by d^-1: spatial measure
scales by d^-3, spacetime measure by d^-5. The cutoff transforms
with the radius, so weighted energy divided by radius and weighted
integrated dissipation divided by radius are invariant.

```python
w = l.rescaling(u,p,1,2,1,[0,0,0,0],"1/100")
assert l.verify_rescaling(u,p,1,2,1,[0,0,0,0],"1/100",w)
```

These are centered cube and polynomial-cutoff quantities, not the
full set of local Caffarelli–Kohn–Nirenberg quantities. No epsilon
regularity threshold is asserted.

## Backward self-similar ancient solutions

For t<0, set

    u(t,x) = (-t)^(-1/2) U(x/sqrt(-t)),
    p(t,x) = (-t)^(-1) P(x/sqrt(-t)).

With stationary divergence-free U, the profile equation is

    -nu Delta U + U/2 + (y dot grad)U/2
        + (U dot grad)U + grad P = 0.

The checker computes the exact polynomial residual and the
weighted stationary energy identity. In dimension three,
writing e=|U|^2/2, the drift contributes
-integral(phi e)/2 - integral(e y dot grad phi)/2 on the
left before rearrangement. Therefore

    nu integral phi |grad U|^2 - integral phi e/2
      = nu integral e Delta phi
        + integral (e+P) U dot grad phi
        + integral e y dot grad phi/2
        + integral phi U dot residual.

An identically zero residual establishes an exact polynomial
profile and its corresponding smooth ancient field for t<0.
It need not have finite energy or decay spatially. For example:

```python
from mathos.research import navier_stokes_ancient as a
U = [[{"powers":[0,1,0,0],"coefficient":1}],
     [{"powers":[0,0,1,0],"coefficient":-1}],[]]
P = [{"powers":[0,2,0,0],"coefficient":-1}]
c = a.certify(U,P,1,1)
assert c["profile_status"] == "exact_polynomial_profile"
assert c["global_polynomial_L3"] == "excluded"
assert a.verify(U,P,1,1,c)
```

## Restricted exclusion results

Every nonzero polynomial velocity on all of R^3 fails to belong
to L^3(R^3) (and also L^2). To see this, select a nonzero component
and a cone of directions on which its highest-degree homogeneous
part is bounded away from zero. For large radii it grows at
least as a positive constant times that power of the radius;
the radial L^p integral diverges for any finite positive p.
The output marks this obstruction for nonzero global polynomials
only. It is not an exclusion of all finite-energy or L^3 profiles.

The separate compact-support diagnostic checks whether the
polynomial velocity extends by zero from the cube as a C^2
field: the value and first two normal derivatives must vanish
on every face. For this special class, a nonzero profile cannot
satisfy the stationary equation inside the cube. Here is the
algebraic argument. Take curl to eliminate pressure. The profile
vorticity W satisfies

    -nu Delta W + W + (y dot grad)W/2
        + (U dot grad)W - (W dot grad)U = 0.

On one face y1=R, both W and its first normal derivative vanish.
If W is not zero, write it as (y1-R)^m times a vector polynomial
with at least one nonzero face trace, where m>=2 is the minimum
normal vanishing order across nonzero components. The normal
second derivative produces a nonzero coefficient of order m-2.
Tangential diffusion has order at least m; all drift, transport
and stretching terms have order at least m-1. Since nu>0, the
coefficient of order m-2 cannot cancel. Hence W=0. With divergence
zero the velocity is harmonic componentwise; zero boundary data
on the cube imply U=0 by the elementary Dirichlet energy identity.
This excludes nonzero compactly supported *single-cube polynomial*
profiles with the specified traces; it is not a general unique
continuation theorem or a general Liouville theorem for ancient flows.
The Python checker tests the traces and full profile residual;
the argument is documented, not mechanically refined.

## Verification and limits

```sh
python -m unittest discover -s tests -p 'test_navier_stokes_localized.py' -v
# From the pinned Mathlib checkout:
lake env lean /path/to/MathOS/formal/NSLocalized.lean
```

Five regression tests cover exact pressure-driven solutions,
nonzero residuals, translated rational zooms, exact affine ancient
profiles, compact face traces, malformed inputs and a degree-70
polynomial with zoom factor 10^-40. Five scoped Mathlib contracts
cover scalar Euclidean scaling, dimensionless energy, drift
bookkeeping and leading diffusion nonvanishing. They do not prove
the local PDE identities or profile exclusion end to end. CI
confirmation is required. There is no fixed application-level
polynomial degree, coordinate size or zoom precision ceiling.
Sparse polynomial expansion, rational bit growth, and finite
machine resources remain constraints.

General nonpolynomial profiles, weak local energy inequalities,
pressure compactness, rescaled sequence extraction, epsilon
regularity and Liouville theorems for arbitrary ancient solutions
remain outstanding. No Millennium Prize solution is claimed.
