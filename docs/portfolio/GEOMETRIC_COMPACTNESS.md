# Certified geometric compactness, singularity analysis and continuum reconstruction

## Targeted audit

The preceding PR #404's repaired pinned workflow 46201283802 passed.
The PR #407 workflow 46201719902 passed its nine-test Python step;
its full pinned replay was still running at the time of branch creation.
This milestone is stacked on #407 and preserves its prior dependency
on #404. The audit inspected geometric_flow.py, topology_foundations.py,
flat_hodge.py, periodic_sobolev.py and the seven-track gap overlay.
These provide explicit flows, finite topology, Fourier Hodge and
periodic compactness but not the metric certificates introduced here.

## Exact Gromov-Hausdorff certificates

For two nonempty finite rational metric spaces, validate separation,
symmetry and every triangle inequality. A correspondence R must project
surjectively to both carriers. Its distortion is the maximum of

    |d_X(x,x') - d_Y(y,y')|

over two pairs in R. The standard correspondence characterization of
Gromov-Hausdorff distance gives the upper bound dis(R)/2. Independently,
the diameter discrepancy divided by two is a lower bound. A supplied
set of more than |Y| distinct points in X with separation delta also
gives a lower bound delta/2: any correspondence assigns two of those
points to the same point of Y. The symmetric obstruction is checked
as well. Equality of lower and upper bounds certifies the exact
distance in these finite models. Otherwise the result is an interval,
not an optimization result. Composed correspondences give the
additive distortion bound by the ordinary triangle inequality.

Example:

```python
from mathos.research import gh_correspondence as gh
a = [[0,2],[2,0]]
b = [[0]]
c = gh.bounds(a,b,[[0,0],[1,0]],[0,1])
assert c["exact"]
assert gh.verify_bounds(a,b,[[0,0],[1,0]],[0,1],None,c)
```

The checker does not search for optimal correspondences or prove an
algorithmic complexity bound. The classical GH characterization
is a stated mathematical dependency, not a newly kernel-checked theorem.

## Rectangular flat-torus geometry and compactness

For positive side lengths L_i the flat torus is the Euclidean quotient
by the rectangular lattice. For points represented by rational lifts
x,y, choose the integer shift nearest to (y_i-x_i)/L_i in each axis.
The segment with velocity delta_i=y_i-x_i-k_i L_i projects to a
minimizing geodesic; the squared distance is sum delta_i^2. The
half-period tie detects multiple minimizing segments. Compactness
implies completeness; the shortest nonzero lattice vector gives
injectivity radius min(L_i)/2; diameter squared is sum L_i^2/4.
The empty product is a point and has no finite injectivity-radius
value in the record. Sectional curvature is zero in the flat model.

A regular grid with m points per circle has covering radius at most
sum L_i/(2m). The checker records the count and radius symbolically
without materializing the grid.

For GH comparison, allow zero side lengths to denote deletion of
collapsed axes. Use a correspondence induced by the same normalized
coordinates in a common unit torus. Reverse triangle inequality for
the Euclidean distance vectors bounds distortion by sum |L_i-L'_i|/2.
Thus

    d_GH(T_L,T_L') <= sum |L_i-L'_i|/4.

The closed parameter box [0,B]^d is compact and this map into compact
metric spaces up to isometry is Lipschitz in the l1 metric. Its image
is compact, including collapsed tori. Grid rounding provides explicit
GH family nets: spacing h gives radius d*h/8. This is a genuine
compactness argument for a restricted family, not general
Gromov precompactness or smooth Cheeger-Gromov convergence.
A shrinking circle may collapse even with identically zero curvature;
therefore curvature control alone does not certify preservation of
dimension or topology.

## Type-I blow-up of explicit Ricci product flows

For product Einstein metrics of round spheres and flat tori,
c_i(t)=c_i(0)-2 lambda_i t, with lambda_i=n_i-1 for sphere factors
and zero for flat factors. For finite first extinction T, let tau=T-t.
Rescale g by 1/tau. The shrinking factors have scale exactly
2 lambda_i and sectional curvature 1/(2 lambda_i) after rescaling.
Other factors expand under rescaling and their rescaled curvature
tends to zero.

The convention for full Riemann tensor norm squared on a round
n-sphere is 2 n(n-1)/c_i(t)^2. Product norms add because mixed
curvature vanishes. Since each sphere scale is at least
2 lambda_i tau, a uniform exact Type-I bound is

    tau^2 |Rm|^2 <= sum_i n_i(n_i-1)/(2 lambda_i^2),

where only sphere factors are included. The certificate checks
this bound at the supplied time and records limiting sectional
curvatures. The formula proves the bound for every valid time
within this explicit ansatz; it does not construct a general
pointed smooth limit or classify arbitrary singularities.
Perelman entropy, noncollapsing and surgery remain open.

## Four-dimensional curvature energy concentration

Let f(x)=(1-x^2)^2 on [-1,1], zero outside. This is C1 and compactly
supported. In dimension d>=2, use a unit-norm commuting generator and
the additive connection

    A_s = s^(-1) prod_j f(x_j/s) dx_1.

Its curvature is dA_s (all brackets vanish), supported in the
l-infinity cube of radius s. Under the energy convention integral
|F|^2, the base energy is

    E = (d-1) integral |f'|^2 (integral |f|^2)^(d-1).

Polynomial integration computes the constants exactly. Rescaling
gives E_s=s^(d-4) E. Dimension four is critical, with constant
positive energy. For any test function phi with l-infinity Lipschitz
constant <=L, the difference between its curvature-energy integral
and E_s phi(0) is at most L s E_s. In dimension four the explicit
scale modulus gives strict error <epsilon uniformly over those tests
for every positive scale <= the returned maximum. Compact support
shrinks to the origin, so the energy measures converge weakly to
E delta_0 in the critical dimension. This is an exact concentration
benchmark, not a sequence of Yang-Mills solutions, a bubbling
theorem, or evidence of a physical mass gap. The connection is C1,
not claimed smooth across the boundary.

## Verification and scope

Three new engines and eleven regression methods are wired into CI.
Tests include independent brute-force lattice distance comparisons,
packing obstructions, exact finite GH distances, non-surjective
correspondences, invalid metrics, high-dimensional symbolic nets,
forged fields, collapse, explicit Type-I bounds, invalid extinction
times and exact critical scaling. Seven separate Lean contracts
cover distortion algebra, norm comparison, nearest-lift inequality,
normalized curvature, critical scaling and finite mass bounds.
The existing pin Lean 4.14.0 / Mathlib
4bbdccd9c5f862bf90ff12f0a9e2c8be032b9a84 is retained, with
warnings-as-errors and axiom reporting rejecting sorryAx.
The new contracts do not refine the Python algorithms or prove the
general GH characterization, smooth convergence or PDE compactness.

```sh
python -m unittest discover -s tests -p 'test_geometric_compactness.py' -v
# In the pinned Mathlib checkout:
lake env lean -DwarningAsError=true /path/to/MathOS/formal/GeometricCompactness.lean
```

The seven-track TGA overlay and source fingerprints include the new
models without closing the general infrastructure nodes or changing
canonical prize obligations. Poincare gains scoped collapse and
Ricci rescaling benchmarks; Yang-Mills gains a critical concentration
benchmark; Navier-Stokes gains supporting compactness distinctions.
Hodge, BSD, Riemann and P vs NP receive only indirect or exploratory
support, not proof transfers. General manifold geometry, uniform
Sobolev/elliptic bounds, noncollapsing, Cheeger-Gromov compactness,
Perelman entropy, PDE bubbling, singularity classification, arithmetic
comparisons and end-to-end formal refinement remain outstanding.
No new Millennium Prize proof is claimed.
