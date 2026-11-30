# Representation-resolved SU(2) spin networks and finite transfer spectra

## 1. Representations and exact Haar projection

Labels n=0,1,... denote twice spin, dimension n+1. The tensor product
V_a tensor V_b decomposes as one copy of V_k for k=|a-b|,|a-b|+2,...,a+b.
Repeated fusion computes the invariant multiplicity exactly. Even
center parity is necessary but not sufficient: V_2 tensor V_4, for
example, has no singlet.

The shared-link Haar integral of a tensor product representation is
the orthogonal projection onto its invariant subspace, since Haar
translation invariance implies that its range is invariant, and the
integral fixes invariant vectors. We construct the projector using
the monomial basis e0^(n-j)e1^j of Sym^n(C^2), with squared norm
1/binomial(n,j) inherited from the symmetric tensor embedding.
The product basis has diagonal Gram matrix G. A weight-zero state
has 2 sum j_i=sum n_i. The raising operator E sends j_i to j_i-1
with coefficient j_i. By complete reducibility into irreducibles,
the kernel of E on weight zero consists precisely of singlets.
Rational row reduction computes this kernel, then weighted
Gram-Schmidt computes orthogonal vectors v_alpha. The projector is
  P = sum_alpha v_alpha v_alpha^T G / (v_alpha^T G v_alpha).
The other weight blocks vanish. Exact replay checks P^2=P,
G P=P^T G, the E-kernel condition and rank against independent
Clebsch-Gordan multiplicities. Inverse oriented factors require
the appropriate dual identification; SU(2) irreps are self-dual,
but this does not mean the basis identification is identity.
The code computes forward tensor projectors and does not claim
general oriented intertwiner contraction from these matrices alone.

## 2. Exact closed character networks

For normalized characters phi_n=chi_n/(n+1), the fusion product is
  phi_a phi_b = sum_k (k+1)/[(a+1)(b+1)] phi_k.
The coefficients are positive and sum to 1. For w>=1 their
weighted sum is at most w^(a+b), so the weighted character l1 norm
is submultiplicative for local central functions.

An actual closed trace network with arbitrary bounded labels is
evaluated using chi_0=1, chi_1=tr U and
chi_(n+1)=tr U chi_n-chi_(n-1).
Center parity and local singlet multiplicities on each link
give exact vanishing when any incident tensor representation lacks
a singlet; the converse need not hold. Orientation is handled in
the trace polynomials by quaternion inverse, not by ignoring duals.
For remaining networks we use spanning-tree gauge fixing followed by
exact rational quaternion polynomials and shared-link Haar moment
contractions, with the existing computational work caps.
This evaluates finite labeled spin-foam character terms, not a
complete non-Abelian multiscale spin foam transformation.

## 3. Representation-marked surface convergence

Use finite central plaquette weight W=1+sum_(n>=1) a_n phi_n
with sum |a_n|<1. For w>1 let r_w=sum |a_n| w^n.
Expanding selected faces and their labels gives a decorated
connected polymer gas on the shared-link plaquette graph.
For each connected support P, the sum of absolute activities
weighted by w^(total label) is <=r_w^|P|, since |phi_n|<=1.
Compatibility depends only on supports. The marked KP proof from
EXTENSIVE_POLYMER_RG and CUBICAL_SURFACE_RG applies also to decorated
polymers, including repeated cluster members. For d=2..4, D=4(2d-3),
mark b>1 and
  3 b r_w (D^2+D+1)<=1
the marked absolute pressure sum is <=eta where
  eta=3 b r_w/(1-3 b r_w D^2).
Omitting clusters whose total support size exceeds K or whose
total highest-weight label exceeds J has error per plaquette <=
eta [b^(-K-1)+w^(-J-1)]. These are extensive cluster-tail bounds
for the supplied microscopic action, not a contraction theorem
for the full generated spin foam RG.

## 4. Gauge-invariant finite-graph transfer

Use a finite simple spatial graph, link Hilbert space of independent
Haar L2 functions, and restrict to functions invariant under all
vertex gauge transformations. For identical central temporal link
kernel W=1+sum a_n phi_n with a_n>=0, sum a_n<1, convolution K
has eigenvalue lambda_n=a_n/(n+1)^2 in sector n, lambda_0=1.
It commutes with the gauge projection and is positive self-adjoint
and finite rank. Peter-Weyl decomposition gives a spin-network
basis with invariant intertwiners at vertices. A nontrivial
invariant network cannot have a vertex incident to exactly one
nonzero label; its nontrivial support contains a cycle.
If g is graph girth and q=max_(n>=1) lambda_n (zero if empty),
the norm of K on the vacuum orthogonal physical space is <=q^g.
For temporal convolution alone this is attained when q>0 by a
character of a shortest simple cycle carrying a maximizing label;
all other links are trivial. When q=0 the excited norm is zero.
On a forest the physical space consists of constants, so no
nontrivial excitation is asserted.

For spatial multiplication D_op by a product of positive
closed-loop character weights with local coefficient sums h_i<1,
let L=prod(1-h_i), U=prod(1+h_i). Then L I<=D_op<=U I.
The sandwiched transfer T=K^(1/2) D_op K^(1/2) is positive
and gauge invariant. Rayleigh quotient on the constant function
gives top eigenvalue >=L, and min-max with the codimension-one
constant orthogonal subspace gives second eigenvalue <=U q^g.
Thus normalized excited ratio <=min(1,U q^g/L).
Positivity supports the temporal transfer reflection form in
this model; it does not prove full lattice or continuum OS axioms.
The spatial envelope may deteriorate exponentially with the
number of factors; no uniform interacting thermodynamic gap
is asserted. The finite-character temporal restriction is
not the weak-coupling exponential Wilson action.

For a temporal spacing a>0, a positive excited spectral ratio
rho<=R<1 implies excitation energy >=-log(R)/a >=(1-R)/a.
If there are no nonzero excited eigenvalues, the ratio is zero
by convention and the statement about positive excited energies
is vacuous. A schedule of externally supplied ratio bounds can
be checked against exp(-a m) with outward rational intervals:
R<=the lower endpoint suffices for target energy gap m.
Failure to certify that inequality is not a no-gap theorem.
Neither finitely many successful checks nor positivity alone
construct a continuum theory.

## 5. Verification and open obligations

Classical Peter-Weyl theory, SU(2) fusion, Haar projection,
Weyl character recurrence, tree gauge reduction, KP convergence
and min-max principles are documented dependencies. The Lean
contracts support arithmetic, projection algebra and ratio/log
inequalities, not end-to-end formalization of representation
theory or spectral reconstruction. Regression replay covers
bounded projectors, fusion, network integration, marked tails,
graph spectral bounds, positivity and scale checks.
No general spin foam RG closure, volume-independent interacting
4D transfer gap, weak-coupling continuum trajectory, field-theory
Borel summability or physical Yang-Mills mass gap is established.
No canonical Millennium claim is promoted.
