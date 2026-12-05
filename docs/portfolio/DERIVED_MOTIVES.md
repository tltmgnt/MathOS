# Finite derived complexes, spectral sequences and Chow correspondences

## Scope and audit

This milestone extends PR #442 (scheme localization, projective
Cech and Chow-Lefschetz). Its nine Python regressions passed
in pinned workflow 46225545755; the final Lean replay was
running at initial audit. No completed prerequisite failure
was identified. The new branch is stacked, not merged.

## 1. Derived cochain complexes over Q

For bounded cochain complexes A and B represented by exact
rational matrices, check the dimensions and d^2=0. For a
degree-zero cochain map f, check d_B f=f d_A at each degree.
Compute the rank of the induced map on cohomology as

    rank H^i(f) = dim(im d_B^(i-1) + f(ker d_A^i))
                  - dim im d_B^(i-1).

Construct Cone(f)^i = B^i direct sum A^(i+1) with differential

    [ d_B    f  ]
    [  0    -d_A].

The cone begins at degree -1 for input complexes starting at zero.
Verify the cone's cohomology directly and compare each dimension
against the long exact cohomology sequence of the cone triangle:
dim H^i(Cone) = dim H^i(B) - rank H^i(f)
                + dim H^(i+1)(A) - rank H^(i+1)(f).
Acyclicity is equivalent to the cochain map being a quasi-isomorphism.
This is an actual finite-dimensional derived-category model; it is
not a construction of D^b(Coh X) for arbitrary schemes.

For the tensor total complex use basis pairs in degrees i,j and
d(a tensor b)=da tensor b+(-1)^i a tensor db. The mixed terms
cancel by the sign convention. Check d^2=0 and independently
compute cohomology dimensions, then compare with the classical
Kunneth formula over the field Q. This models the derived tensor
product for bounded complexes of vector spaces, which are flat.
It does not compute Tor over an arbitrary coordinate ring.

## 2. Filtered spectral pages

A weight w in 0..5 for each basis vector specifies the decreasing
filtration F^p C^i = span{vectors of weight >=p}. Every nonzero
differential entry must preserve or increase the weight.
Extend the filtration by the full space below zero and zero
above five. Define

    Z_r^(p,i) = F^p C^i intersect d^(-1)(F^(p+r) C^(i+1)).

In particular Z_0=F^p because the filtration is preserved.
For r>=1, the standard spectral-sequence page is

    E_r^(p,i-p) =
      Z_r^(p,i) /
      (Z_(r-1)^(p+1,i) + d Z_(r-1)^(p-r+1,i-1)).

Compute the numerator by restricting differential columns
to weight >=p and taking the kernel of rows of weight <p+r.
Embed that kernel into the original coordinate space.
Build the denominator as the sum of the two indicated
column spaces, verify containment, and subtract ranks.
The page differential induced by d goes from (p,i) to
(p+r,i+1) in this indexing. Verify that numerator images
lie in the target numerator and denominator images lie
in the target denominator. Compute the rank modulo the
target denominator by joining columns and subtracting its
rank. Targets outside the supported weight range are zero.

For consecutive pages compare the independently computed
dimensions with the previous dimension minus incoming and
outgoing differential ranks. This computes dimensions and
differential ranks, not a full chosen quotient-basis model
of every map or multiplicative spectral sequence. The
regressions include a nonzero d_2, which cannot be detected
by assuming E_1 degeneration. For r>=6 no differential
can increase a weight by r inside 0..5; page 7 is stable.
Check the sums of the final graded dimensions against
the total cohomology dimensions. The classical convergence
theorem for bounded filtered complexes identifies E_infty
with associated graded cohomology. No general geometric
Hodge-to-de Rham degeneration is inferred.

## 3. Chow correspondences and realization

For X and Y products of projective spaces use their known
rational Chow rings with hyperplane monomial bases. Write
D_X=sum d_i. A degree-preserving correspondence from X
to Y is a class in CH^(D_X)(X times Y)_Q. Its action is

    alpha -> (pr_Y)_*(pr_X^* alpha * correspondence).

The pushforward integrates the X factor, extracting exactly
its top monomial. Thus if U is a source basis monomial
with exponents u, its Poincare dual is the monomial with
exponents d-u. For a rational graded matrix M with entries
M[v,u], construct the explicit algebraic cycle

    sum_(u,v) M[v,u] h_X^(d-u) h_Y^v.

The condition |u|=|v| for every nonzero coefficient makes
the cycle homogeneous of the required codimension.
The checker reconstructs its action and requires exact
equality to M. This is an exhaustive realization of
degree-preserving maps for this already-known Tate family,
not arbitrary rational Hodge classes on other varieties.

For composable correspondences, multiply their pullbacks
on X times Y times Z and integrate the middle factor.
The monomial rule retains exactly pairs of exponents
on Y that add to its top exponent vector. Independently
compute matrix multiplication of their actions and check
equality. This uses the classical projective product Chow
presentation, Poincare duality and the cycle map isomorphism.

An idempotent graded matrix defines an idempotent Chow
correspondence since the monomial action is faithful.
For each codimension compute its rank and check trace equals
rank; these ranks give the multiplicities of the corresponding
Tate summands in the image motive, using the known Tate
decomposition of projective products. This includes nondiagonal
projectors and is not limited to selecting individual basis
monomials. Non-idempotent or degree-changing inputs are rejected.
No general Chow motive category, algebraic K-theory or
standard conjecture proof is claimed.

## 4. Verification and remaining gaps

Three engines, nine regression methods and five scoped Lean
contracts are integrated into the pinned Lean 4.14.0 / Mathlib
4bbdccd9c5f862bf90ff12f0a9e2c8be032b9a84 workflow, with strict
warnings and sorryAx checks. Lean contracts address supporting
cone/tensor cancellations, page rank arithmetic and idempotent
algebra, not full end-to-end refinement. Tests cover quasi-
isomorphism and non-isomorphism, invalid chain maps, tensor
Kunneth dimensions, nonzero higher differentials, incompatible
filtrations, correspondence composition, degree validation,
nondiagonal projectors and forged certificate rejection.

The TGA overlay records relevance to all seven research tracks,
with zero canonical claim promotions. General derived sheaves,
coherent resolutions, algebraic de Rham hypercohomology,
comparison theorems, arbitrary motives and rational Hodge
class realization remain outstanding. No Millennium Prize
solution is claimed. New CI outcomes must be independently checked.

Run:

    python -m unittest discover -s tests -p 'test_derived_motives.py' -v

In the pinned Mathlib checkout:

    lake env lean -DwarningAsError=true /path/to/MathOS/formal/DerivedMotives.lean
