# Nonabelian differential geometry, periodic Sobolev compactness and global comparison

## Audit and integration

The pinned workflows for PR #399 (run 46196642639) and PR #402
(run 46196650715) succeeded after earlier weak-star reference repairs.
Both PRs were merged into intermediate topology branches rather than main.
This branch integrates their verified stack with main at
edb158c9963bffb0f05c809ffdc6cc08297fe6b9, retaining the independently
merged Galerkin-continuum and Navier-Stokes continuation milestones.

| Audited source | Prior scope | Added scope |
|---|---|---|
| polynomial_forms.py | Scalar affine exterior calculus | Matrix-valued forms and covariant derivative |
| yang_mills_engine.py | Finite lattice gauge fields | Polynomial GL(r) continuum connection |
| weak_compactness.py | Weighted sequence nets | Periodic Fourier Sobolev estimates |
| navier_stokes_continuum.py | Local Wiener contraction | Independent L2 time-space compactness |
| characteristic_classes.py | Split projective-product Chern classes | Trace forms and transgression |
| arithmetic_cohomology.py | Finite-field Galois models | Split-torus algebraic de Rham comparison |
| topological_gaps.py | Seven-track infrastructure overlay | Scoped evidence and remaining gaps |

This is a targeted audit rather than an exhaustive repository inventory.

## 1. Matrix-valued differential geometry

Use an r by r matrix of the existing scalar polynomial form term lists.
Matrix wedge multiplication preserves multiplication order. For a connection
A and degree-k adjoint-valued form B, the engine computes

    F = dA + A wedge A
    D_A B = dB + A wedge B - (-1)^k B wedge A.

It checks Bianchi D_A F=0 and D_A^2 B=F wedge B-B wedge F.
A polynomial gauge g must come with a polynomial inverse h; both products
must be identity. The transformed connection h A g+h dg is checked to
have curvature h F g. This is a smooth connection on a trivial affine
real bundle, not a general bundle atlas or a unitary gauge condition.

```python
from mathos.research import nonabelian_forms as nf
a=[[[], [[[0,0],[0],1]]], [[[[0,0],[1],1]], []]]
c=nf.connection(2,2,a)
assert nf.verify_connection(2,2,a,c)
```

## 2. Chern-Weil forms and transgression

For k>=1, compute tr(F^k), verify closedness and obtain an exact affine
primitive by radial contraction. For two connections, B=A1-A0, the
linear path has curvature F_t=F0+t D_0 B+t^2 B^2. The engine integrates
k tr(B F_t^(k-1)) over t in [0,1] using exact polynomial arithmetic and
checks that its exterior derivative equals tr(F1^k)-tr(F0^k).
These are unnormalized trace forms, not integral Chern classes or
secondary invariants modulo periods. Positive-degree classes vanish
on the trivial affine base. General bundle gluing and integrality
remain separate mathematical obligations.

## 3. Periodic Sobolev compactness

On the torus of period 2*pi with normalized Haar measure, write
lambda_k=1+|k|^2. For integer orders s>r>=0 and squared H^s bound E,
cubic Fourier projection P_N has squared H^r tail at most

    E / (1+(N+1)^2)^(s-r).

The retained finite-dimensional ball is bounded and totally bounded.
The tail estimate thus proves compact embedding in this periodic model,
using completeness of H^r.

For a family on [0,T] with integral squared H^s norm <=E and
distributional time derivative integral squared H^-b norm <=D,
each retained Fourier coefficient is H^1 in time. For cell length h,
the mean approximation satisfies

    integral_I |v-mean_I(v)|^2 <= h^2 integral_I |v'|^2.

This follows by Jensen and the fundamental theorem of calculus with
Cauchy-Schwarz. For M equal time cells and spatial projection P_N, the
squared L2_t H^r error is bounded by

    E / (1+(N+1)^2)^(s-r) + (T/M)^2 (1+d*N^2)^(r+b) D.

The two errors are orthogonal by Fourier support. Finite-rank
approximants are bounded in L2_t H^r, so arbitrary accuracy yields
relative compactness. This is a quantitative periodic, p=2
Aubin-Lions-type result under explicit uniform hypotheses, not a
general-domain theorem or a proof of those hypotheses for Navier-Stokes.
For finite real Fourier/time-polynomial representatives, the code
checks conjugate symmetry, both energies, cell means and actual
squared error by exact integration. It also supplies the conditional
L1 product error bound 2 B e from L2 errors <=e and norms <=B.

## 4. Global split-torus cohomology

For (G_m)^n over Q, a Laurent form is a sum of z^m dlog(z_I) terms.
The differential on a fixed Laurent exponent is exterior multiplication
by m. For nonzero m, contraction by m divided by its squared norm
gives d h + h d = id; the zero mode has zero differential.
The checker verifies the full contraction identity, so a closed form
is exact iff its zero mode vanishes. The zero-mode wedge basis gives
the exterior cohomology ring of dimension binomial(n,k) in degree k.

Over C, (C*)^n retracts onto (S^1)^n. Coordinate periods of a closed
form divided by (2*pi*i)^k recover its zero-mode coefficients:
the exact part integrates to zero and each log basis pairs with the
corresponding oriented coordinate cycle. This is a comparison for the
explicit split-torus family, not a general projective Hodge, etale,
or number-field comparison. Normalized periods use the stated scaling,
not a claim that unnormalized rational forms are rational Betti classes.

Monomial maps given by integer exponent matrices induce the exterior
powers on zero-mode classes. Pullback is checked to commute with d,
including when a nonzero Laurent exponent maps to zero. Cup products
of closed forms are checked against the wedge of their zero modes.

## 5. Verification and TGA

Three new engines are linked into the seven-track TGA infrastructure
overlay and source fingerprint list. All canonical proof states and
general infrastructure nodes remain unchanged. The nonabelian/Sobolev
Lean file has nine scoped contracts for algebraic Bianchi and path
identities, matrix trace, error budgets, weighted tails, product bounds
and abstract contraction. It is not a formal refinement of the
Python implementation or the global mathematical comparisons.
CI uses the existing Lean 4.14.0 / Mathlib pin, warnings-as-errors
and sorryAx rejection for the new file.

```sh
python -m unittest discover -s tests -p 'test_nonabelian_sobolev.py' -v
# In pinned Mathlib checkout:
lake env lean -DwarningAsError=true /path/to/MathOS/formal/NonabelianSobolev.lean
```

Adversarial tests cover noncommuting matrices, bad inverse and forged
curvature, trace transgression, strict Sobolev order gap, very large
symbolic cutoff, exact cell variance, rejected energy and reality
conditions, Laurent contraction, nonclosed forms, period transport,
and no TGA claim promotion.

General smooth bundles, Chern-Weil integrality, unrestricted domains,
uniform estimates for actual PDE solution families, global Hodge and
arithmetic comparisons, Ricci-flow reconstruction, computational
lower-bound transfer, and end-to-end formal refinement remain open.
No Millennium Prize proof is claimed.
