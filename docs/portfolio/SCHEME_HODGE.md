# Scheme localization, projective Cech cohomology and Chow-Lefschetz certificates

## Audit

PR #440 passed all eleven workflows, including pinned Mathlib run
46223891069 and the modular Galois/Iwasawa Python and Lean steps.
This milestone builds on that draft without merging it. Existing
rational_ideals.py, projective_hodge.py, characteristic_classes.py,
rational_cohomology.py and torus_de_rham.py are retained. The new
engines extend their exact arithmetic to coordinate-ring presentations,
a sheaf cohomology model and primitive intersection pairings.

## 1. Principal opens and standard projective charts

For A=Q[x_1,...,x_n]/I and f a polynomial, the principal open D(f)
has coordinate ring

    A_f = Q[x_1,...,x_n,t]/(I,t*f-1).

Put t first in lexicographic order. The existing Buchberger engine
constructs a basis, then independently checks provenance, both ideal
inclusions and all S-pairs. The elimination theorem identifies the
basis members independent of t as a Groebner basis of the contraction

    (I,t*f-1) intersect Q[x] = I:f^infinity.

Indeed f is a unit in A_f; conversely an element vanishes in A_f
exactly when some power of f annihilates it in A. The unit ideal
certifies an empty principal open. This correctly preserves
scheme-theoretic information rather than replacing I by its radical.
For a homogeneous ideal in n+1 variables the standard chart of Proj
where x_i is nonzero has the presentation obtained by setting x_i=1.
The engine rejects nonhomogeneous generators and computes the
dehomogenized ideal basis. This is not a general gluing,
scheme-isomorphism, radical or smoothness algorithm. Classical
localization, Proj chart and elimination theorems are dependencies.
The number of variables is capped, but Groebner work can still grow
substantially and no polynomial runtime guarantee is made.

## 2. Cech cohomology of O(k) on projective space

Use the standard affine cover of P^n by U_i = D_+(x_i).
All nonempty finite intersections are affine, and the quasi-coherent
line bundle O(k) is acyclic on them. Thus the standard Cech complex
computes its sheaf cohomology by the classical affine acyclicity
theorem. Sections on U_S have a Laurent monomial basis with exponent
vectors e of total degree k, and a negative exponent is allowed only
at an index in S. Restrictions preserve the monomial. Hence the
Cech complex is a direct sum of weight complexes over all such e.

For a fixed exponent vector let J={i:e_i<0}. Its degree-j basis is
the ordered subsets S of size j+1 containing J. The coboundary is the
alternating deletion differential with missing source terms zero.
The checker builds the actual rational matrices, verifies d^2=0
and computes their ranks and harmonic representatives.

If J is empty the weight complex is the ordinary unaugmented
simplex complex and has H^0 of dimension one. If J is the entire
vertex set only the degree-n term survives. Otherwise choosing a
vertex outside J gives the usual signed insertion/deletion
contracting homotopy; the empty subset is not present because J is
nonempty. This proves vanishing of all mixed-sign weights.
Counting nonnegative vectors of sum k and strictly negative vectors
of sum k gives

    h^0(O(k)) = binom(n+k,n) for k>=0, otherwise 0;
    h^n(O(k)) = binom(-k-1,n) for k<=-n-1, otherwise 0;
    h^j(O(k)) = 0 for 0<j<n.

The code checks the Euler characteristic generalized binomial
(k+1)...(k+n)/n! and dimensions under the Serre dual twist -k-n-1.
The formula covers all twists in the resource cap; this is not an
algorithm for general coherent sheaves or algebraic de Rham
hypercohomology. The per-weight matrices and combinatorial formula
are separate from the classical sheaf-cohomology comparison theorem.

## 3. Chow intersection and Lefschetz pairings

For X=product P^{d_i}, use the known rational Chow ring

    CH*(X)_Q = Q[h_i]/(h_i^{d_i+1}).

The classical cycle class map identifies this with the even rational
cohomology ring, with h_i of Hodge type (1,1). This family is already
known to satisfy the rational Hodge conjecture; the implementation
does not establish a new case. Multiply homogeneous classes by sparse
rational polynomial arithmetic with the specified truncation. In top
codimension D=sum d_i the coefficient of product h_i^{d_i} is the
degree, with the top monomial normalized to a point class.

For an ample class L=sum w_i h_i with positive integral weights,
and 0<=2p<=D, form the matrix of multiplication by L^{D-2p}
from CH^p to CH^{D-p}. Enumerate both monomial bases, and verify full
rank by exact rational elimination. The primitive subspace is the
kernel of multiplication by L^{D-2p+1}. The signed pairing is

    B(u,v)=(-1)^p degree(u*v*L^{D-2p}).

Compute its Gram matrix in a rational primitive kernel basis and
check positive definiteness by the existing exact PSD witness and
full-rank test. This directly verifies the hard Lefschetz and
Hodge-Riemann statements in the represented finite ring. For example,
on P^1 x P^1, with L=h_1+h_2, the primitive generator h_1-h_2 has
signed self-pairing 2. No general Hodge decomposition or Hodge class
realization is inferred from these identities. Resource caps are
six factors, total dimension at most sixteen and ring size at most
256 monomials.

## 4. Assurance

Three engines, nine regression methods and five scoped Lean
contracts are wired into the strict pinned Lean 4.14.0 / Mathlib
4bbdccd9c5f862bf90ff12f0a9e2c8be032b9a84 workflow, with sorryAx
rejection. Contracts check a localization unit, saturation
consequence for invertible f, alternating cancellation and positive
pairing identities. They do not fully formalize elimination,
sheaf cohomology or Hodge theory. The regression targets include
nonreduced empty opens, nonhomogeneous input rejection, Cech
weight types, dual dimensions, ample-weight validation, primitive
pairing and forged certificate rejection. New CI is pending.

Seven-track TGA source fingerprints and scoped relevance are updated.
No canonical claim is promoted. General scheme descent, coherent
sheaf resolutions, comparison theorems, general cycle class
realization and end-to-end refinement remain outstanding. No
Millennium Prize proof is claimed.

Run:
    python -m unittest discover -s tests -p 'test_scheme_hodge.py' -v

In the pinned Mathlib checkout:
    lake env lean -DwarningAsError=true /path/to/MathOS/formal/SchemeHodge.lean
