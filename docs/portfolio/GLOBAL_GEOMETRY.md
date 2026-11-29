# Global differential geometry and mathematical reconstruction

## Audit

PR #404's Python suite (12 tests) passed in workflow 46200788799,
and its nine Lean declarations printed ordinary axioms only, but
warnings-as-errors rejected an unused hypothesis in product_error.
That hypothesis was removed on #404 in commit 3193d0f9e94beaf3f3a3c78b7531aceadb6c9665.
This milestone is stacked on that repair; full rerun is required.
The prior #399 and #402 pinned workflows succeeded. The #404 stack
already preserves the independent main-branch Navier-Stokes additions.

| Existing module | Prior scope | Added scope |
|---|---|---|
| nonabelian_forms.py | Polynomial connections on trivial bundles | Flat quotient bundles and commuting Yang-Mills evolution |
| torus_de_rham.py | Algebraic Laurent de Rham classes and periods | Analytic Hodge decomposition on a compact flat torus |
| elliptic_variational.py | One-dimensional periodic scalar coercive operator | Arbitrary-dimensional flat form Laplacian and Green estimates |
| rational_cohomology.py | Finite rational cochain Hodge decomposition | Global Fourier-mode decomposition |
| topological_gaps.py | Scoped seven-track infrastructure | Global geometry evidence and explicit remaining gaps |

The audit is targeted, not a complete repository or Mathlib inventory.

## 1. Riemannian metric jets

The coframe E is an upper triangular matrix of rational polynomials
with diagonal 1. Thus E is everywhere invertible and g=E^T E is
positive definite on all of R^n. This avoids attempting to infer
positivity from finitely many samples. At an exact rational point,
differentiate metric entries analytically to second order and use
the triangular inverse to compute g inverse and its derivatives.

The engine evaluates the Levi-Civita connection
Gamma^k_ij = (g^kl/2)(partial_i g_jl + partial_j g_il - partial_l g_ij),
its derivative, and R^a_bij for R(partial_i,partial_j)partial_b.
It checks torsion freeness, metric compatibility, the algebraic
curvature symmetries and first Bianchi identity. Ricci is the
contraction R^a_baj and scalar curvature the metric trace.
For a supplied polynomial scalar it also evaluates the covariant
Hessian and Laplace-Beltrami operator div grad (nonpositive spectral
sign on compact manifolds). These are exact pointwise jets, not
certificates of global curvature bounds, completeness or atlas
compatibility for arbitrary manifolds.

## 2. Global quotient charts and flat bundle reconstruction

The smooth base is R^d/Z^d. Local charts are inverses of the quotient
on sufficiently small open cubes; different lifts differ by integer
translations on connected overlaps. The code checks exact coordinate
changes and identity Jacobians. Given d invertible, pairwise
commuting rational matrices, the representation rho(m) is their
product with integer powers. Two-sided inverses are supplied and
verified. Binary powering checks arbitrarily large lattice
displacements subject to available resources.

The action (x,v) -> (x+m,rho(m)v) on the product is free and properly
discontinuous, by the action on the base; the quotient is a genuine
smooth flat vector bundle. The analogous action on GL(r,R) gives its
principal frame bundle. The local zero connection descends because
transitions are constant. The checker verifies transition composition
and computes global parallel sections as joint holonomy-fixed vectors
using exact rational nullspace calculations. Vanishing curvature does
not imply trivial holonomy, global parallel frames or vanishing
integral torsion characteristic classes. General smooth bundle
transition functions and arbitrary atlas verification remain open.

## 3. Global Fourier Hodge decomposition

On the flat 2*pi-periodic torus with normalized Haar measure, input
forms have finite Gaussian-rational Fourier coefficients with
conjugate symmetry. At frequency k, d is i times exterior
multiplication by k and delta is -i times contraction by k.
Their anticommutator is |k|^2 times the identity. The positive Hodge
Laplacian therefore has kernel the constant forms, and its Green
operator divides every nonzero mode by |k|^2. For each input the
engine constructs

    a = H a + d delta G a + delta d G a

and verifies pairwise orthogonality, norm conservation, the
differential identities and the Laplace multiplier. The harmonic
dimension is binomial(n,k). This is a global analytic Hodge
decomposition in the flat periodic model, with exact finite-mode
witnesses. By Parseval and completeness the bounded projections
extend to the full L2 form space, and for smooth forms the
decomposition remains smooth. These analytic extension arguments
are stated dependencies rather than Lean-refined constructions.

For nonzero modes, lambda=|k|^2>=1, and (1+lambda)^2/lambda^2<=4.
Thus the Green operator gains two Sobolev derivatives with
norm <=2 between the indicated Fourier Sobolev spaces. The code
replays the squared norm inequality for supplied coefficients.
This does not give general variable-coefficient elliptic regularity
or the projective (p,q) Hodge theorem.

## 4. Explicit geometric evolution

For a product of round unit spheres and flat tori, let each fixed
factor metric be scaled by c_i(t)>0. Its Einstein constant lambda_i
relative to the fixed metric is n_i-1 for spheres and 0 for tori.
The unnormalized Ricci equation gives

    c_i(t)=c_i(0)-2 lambda_i t.

The engine computes scale, sectional and Ricci eigenvalues, scalar
curvature, squared volume ratio, and first shrinking factor extinction.
Uniform interval bounds are valid strictly before extinction.
Mixed sectional curvatures lie between zero and the largest factor
curvature. These are explicit family estimates, not a general
geometric compactness theorem, singularity classification or surgery.

For the flat periodic torus, fix a constant skew-symmetric real
matrix X and a coclosed scalar 1-form a. The SO(r) connection A=X a
takes values in a commuting one-dimensional Lie algebra sector.
Curvature is X da; the Yang-Mills heat equation reduces to
partial_t a=-delta d a. The checker verifies its Fourier symbol,
records exact symbolic exp(-|k|^2 t) decay, and computes the
energy as a finite sum of positive coefficients times
exp(-2|k|^2 t) using the Frobenius norm of X and normalized Haar
measure. No numerical exponential enclosure or general interacting
nonabelian evolution is claimed.

## 5. Verification

Four new engines, nine Python regression methods and eight scoped
Lean statements are integrated into the existing seven-track TGA
campaign and pinned CI. The contracts address coordinate translations,
fixed vectors, coframe positivity, Christoffel algebra, abstract
Hodge reconstruction, a Green multiplier bound and Ricci scaling.
They do not prove the concrete Python implementations or the full
geometric comparison theorems. CI uses Lean 4.14.0 and the existing
Mathlib revision, warnings-as-errors, and axiom reporting with
sorryAx rejection.

```sh
python -m unittest discover -s tests -p 'test_global_geometry.py' -v
# In pinned Mathlib checkout:
lake env lean -DwarningAsError=true /path/to/MathOS/formal/GlobalGeometry.lean
```

Adversarial fixtures include flat and curved coframes, invalid
positivity assumptions, forged curvature, noncommuting holonomy,
bad inverse, global sections with nontrivial sign monodromy, large
lattice displacement and frequency, malformed real Fourier inputs,
wrong Coulomb condition and invalid post-extinction times.

## 6. Seven-track scope

Navier-Stokes gains metric differential operators and periodic
elliptic estimates; actual PDE family bounds remain outstanding.
Yang-Mills gains global flat bundle and scoped heat-flow models;
general interacting evolution and quantum mass gap remain outstanding.
Hodge gains analytic harmonic representatives for flat tori;
general projective Hodge and algebraic cycle realization remain open.
Poincare gains exact metric jets and explicit Ricci scaling, not
general flow surgery or reconstruction of the established proof.
BSD and Riemann receive only supporting geometric/invariant models,
not arithmetic rank or spectral-zero correspondence results.
P vs NP receives optional invariant computations, not complexity
lower bounds. No canonical claim is promoted.

The overall milestone is deliberately scoped to explicit models.
Arbitrary smooth manifolds and bundles, integral characteristic
class comparison, variable-coefficient elliptic regularity,
Cheeger-Gromov compactness, general geometric evolution, arithmetic
cohomology comparison and end-to-end Lean refinement remain open.
