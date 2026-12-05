# Nonabelian quantum gauge theory: Haar characters and constructive strong-coupling bounds

## Audit and scope

This milestone builds on PR #420. At the start of the audit, PR #413's
repaired pinned Mathlib workflow 46205987034 and PR #418's pinned workflow
46206204479 had passed. PR #415's standalone replay was running; #418
includes the #415 contracts. PR #420's Python Euclidean gauge regression
step passed in workflow 46206685908; its final Lean result was pending.
The targeted audit examined classical SU(n) lattice configurations,
planar Z2 probability, positive transfer models, interval arithmetic,
the TGA overlay and pinned verification workflow. The new engines
integrate over actual compact SU(2) and SU(3) Haar laws analytically,
rather than sample a finite subgroup or a set of rational configurations.

## 1. Compact character arithmetic

Use normalized Haar probability on SU(n), n=2 or 3. The SU(2) labels
are nonnegative twice-spin integers j, dimension j+1. The Clebsch-Gordan
tensor rule is

    chi_a chi_b = sum_{j=|a-b|, step 2}^{a+b} chi_j.

For SU(3) use highest weights (p,q), dimension
(p+1)(q+1)(p+q+2)/2. Multiplication by the fundamental character
has summands (p+1,q), (p-1,q+1) if p>0, and (p,q-1) if q>0.
Multiplication by the antifundamental is obtained by interchanging
p and q before and after this rule. Tensor factors are restricted
to fundamentals and antifundamentals in SU(3), whereas the density
and Fourier laws below allow arbitrary irreducible labels.
Integer multiplicities are accumulated exactly; total dimensions
are independently checked. The normalized Haar integral of a
character product equals its trivial-representation multiplicity,
by classical character orthogonality. These representation-theoretic
rules are mathematical dependencies, not new Lean proofs of
Peter-Weyl or the classification of irreducibles.

A real conjugation-symmetric central density is specified by

    w(g)=1+sum_pi a_pi chi_pi(g), a_pi>0,
    B=sum_pi a_pi dim(pi)<1,

with finitely many distinct nontrivial irreducibles. Dual labels
have equal coefficients. Character bounds |chi_pi|<=dim(pi) give
1-B<=w<=1+B and Haar normalization gives integral w=1. Schur
orthogonality makes convolution by this central probability
diagonal in Peter-Weyl sectors with eigenvalues r_pi=a_pi/dim(pi),
the constant eigenvalue one, and zero in absent nontrivial sectors.
The multiplicity of each full matrix-coefficient sector is
dim(pi)^2. Convolving b independent copies replaces each coefficient
by dim(pi)*r_pi^b. All coefficients and positivity envelopes
are computed with rational arithmetic. The density family is
a restricted polynomial character model, not the full Wilson
exponential action or arbitrary coupling.

## 2. Open planar compact-group gauge probability

For an open rectangular plaquette lattice, use independent normalized
link Haar measures as the reference and density prod_p w(U_p),
where U_p is the oriented plaquette holonomy. Central weights make
the law vertex-gauge invariant. Horizontal links and the vertical
links at x=0 form a spanning tree. In axial gauge all tree links
are identity; the remaining vertical links in each row are in
bijection with the ordered plaquette products. Haar invariance
makes this triangular substitution measure preserving. Thus
the plaquette coordinates are independent with density w and
the normalized partition function is one. The argument is for
open planar geometry, not a periodic torus or higher dimensions.

For an oriented rectangle containing A plaquettes, integrate the
plaquette variables successively in the representation pi.
Each independent central plaquette contributes the scalar r_pi
times the identity, with conjugations immaterial by centrality.
Equivalently, in axial gauge the two vertical sides of each row
differ by a product of independent central plaquette variables;
integrating across the rows supplies the product of these scalars.
The normalized Wilson expectation is

    E[chi_pi(U_boundary)/dim(pi)] = r_pi^A.

The trivial representation has expectation one, and an absent
nontrivial sector gives zero for positive A. This is an exact
nonabelian planar area-law model. Disjoint square b by b blocks
give a central convolution marginal w^{*b^2}; the checker records
that block law, not a higher-dimensional renormalization flow.

## 3. Nonabelian compact-group Markov reflection and gap

Separately, consider the stationary Haar Markov chain on SU(n)
with transition density w(g^-1 h). Its convolution transfer
operator T is self-adjoint and nonnegative by the character
coefficients. The vacuum is constant. The positive-time
reflection form for insertions (t_i,f_i) is

    K_ij = <f_i,T^(t_i+t_j) f_j>
         = <T^ti f_i,T^tj f_j>.

The checker evaluates it for real conjugation-symmetric finite
character combinations with integer t_i>=1 using orthogonality,
then verifies exact LDL^T and computes the nullspace quotient.
The full nonnull sector has dimension 1+sum dim(pi)^2.
Zero transfer sectors are removed before taking a logarithm:
-log(T) is not a finite Hamiltonian on the kernel. If nontrivial
sectors are present and rho=max r_pi, the reconstructed positive
sector has a Hamiltonian gap lower bound (1-rho)/h at time step
h>0, since -log(rho)>=1-rho. No excited gap is reported if only
the vacuum remains. For a nontrivial irreducible character the
connected stationary correlation at step k is r_pi^k, with
absolute bound rho^k. At k=0 even an absent sector has correlation
one, as it still has Haar norm one. These are exact Markov
transfer benchmarks, not the transfer operator of an interacting
four-dimensional gauge field or the full OS axiom system.

## 4. Volume-uniform strong-coupling polymer and correlation bounds

For an open rectangular d-dimensional lattice, d>=2, use the
same plaquette density product relative to independent link Haar
measure. Write w=1+f, |f|<=B. Expanding the product by selected
plaquette subsets, partition each subset into connected components
in the graph joining plaquettes that share a link. Edge-disjoint
components factor under product Haar measure. This is an exact
hard-core polymer partition representation: each connected
plaquette set gamma has activity z(gamma)=integral prod f_p,
bounded by B^|gamma|. Polymers are incompatible when they overlap
or share an edge. The graph maximum degree is bounded by

    D=4*(2*(d-1)-1).

The number of connected size-k sets containing a fixed plaquette
is at most D^(2(k-1)): choose a deterministic rooted spanning tree
and traverse each of its edges twice. The visited vertex set
recovers the original set. Using exp(k)<=3^k, the weighted activity
sum at an anchor is bounded by

    S <= 3 B/(1-3 D^2 B),

when q=3D^2 B<1. Each polymer of size s has at most s(D+1)
possible anchors for incompatible polymers. Thus the classical
Kotecky-Preiss sufficient criterion with a(gamma)=|gamma|
holds if (D+1)S<=1. The checker reports the sufficient
absolute cluster-expansion convergence condition uniformly
over open finite volumes, with the anchored weighted activity
tail bounded by 3 B q^(K-1)/(1-q). The latter is a polymer
activity tail, not a bound for a truncated log-partition
cluster series. No convergence claim is made outside the
sufficient condition. The Kotecky-Preiss convergence theorem
is explicitly an external classical mathematical dependency.

For single-link conditional distributions, changing a different
link changes only shared plaquette factors. For one factor
in [1-B,1+B], the normalized tilted law differs in total variation
from the common base law by at most B/(1-B), as follows directly
from the normalized density. Comparing two such factors and
telescoping the shared factors bounds the influence by
2B/(1-B) times the number of shared plaquettes. Each link is
in at most 2(d-1) plaquettes and each contains three other links.
The Dobrushin influence row-sum upper bound is therefore

    alpha=12(d-1) B/(1-B).

If alpha<1, the classical Dobrushin comparison theorem applies.
For bounded real observables F,G on disjoint link supports A,C
at graph distance at least l>=1 (link adjacency means sharing
a plaquette), conditioning on C and summing influence paths gives
a difference of conditional F expectations bounded by
osc(F)|A| alpha^l/(1-alpha). Taking covariance with G gives

    |Cov(F,G)| <= osc(F) osc(G) |A| alpha^l/(1-alpha).

The code also uses the elementary bound osc(F)osc(G). The
support size, distance and oscillation bounds are supplied
hypotheses, not independently checked for a concrete observable.
Dobrushin comparison is another stated classical dependency.
This is a uniform lattice strong-coupling correlation bound
on actual compact-group plaquette measures; it is not a
continuum physical gap or a weak-coupling estimate.

## 5. Scaling obstruction and remaining continuum gap

For the restricted density envelope B<1, a nontrivial irrep of
dimension d_pi has rate r_pi<=B/d_pi^2. At fixed physical
area A>0 and cell area a with N=A/a an integer,

    E[W] <= (B/d_pi^2)^N,
    -log(r_pi)/a >= (1-B/d_pi^2)/a

when the rate is positive. For zero rate, Wilson expectation
vanishes identically (formally infinite tension). The rational
lower bound remains valid. Even allowing the density coefficients
to vary with a inside this envelope, the nontrivial rate stays
uniformly away from one. The fixed-area expectation vanishes
and the physical tension lower bound diverges as a->0.
Consequently this strong-coupling family cannot simply be
rescaled to a nonzero finite-tension planar area law. The
implementation records this obstruction rather than assert
continuum reconstruction. It is not a no-go theorem for general
SU(n) lattice actions or continuum Yang-Mills.

## 6. Verification

Three engines, eleven adversarial regression methods and eight
separate Lean contracts are wired into the pinned Lean 4.14.0 /
Mathlib 4bbdccd9c5f862bf90ff12f0a9e2c8be032b9a84 workflow with
strict warnings and sorryAx rejection. The tests cover SU(2)
tensor decomposition, SU(3) branching and duality, positivity
and conjugation checks, convolution, rectangular Wilson areas,
reflection null directions, absent sectors, scaling obstruction,
polymer tails, Dobrushin thresholds, and forged certificates.
Lean contracts verify supporting scalar positivity, power,
logarithm, geometric-budget and reflection-square inequalities.
They do not formalize the general representation-theoretic
or cluster/comparison theorems or refine the Python engines.

The seven-track TGA overlay and source fingerprints preserve
all canonical proof states. Yang-Mills gains the direct scoped
support described above; the other six tracks receive indirect
or optional supporting infrastructure. General weak-coupling
multiscale control, four-dimensional physical transfer spectrum,
continuum tightness, full OS axioms, nontrivial continuum
construction and uniform physical mass gap remain open.
No new Millennium Prize solution is claimed.

Run:

```sh
python -m unittest discover -s tests -p 'test_nonabelian_haar.py' -v
# In the pinned Mathlib checkout:
lake env lean -DwarningAsError=true /path/to/MathOS/formal/NonabelianHaar.lean
```
