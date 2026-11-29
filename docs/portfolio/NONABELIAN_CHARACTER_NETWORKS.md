# Non-Abelian lattice character networks and spatial coarse moments

## Prerequisite audit

PR #467 originally failed its Python transfer tests (pinned run
46270207994). The Walsh characters used the bit count of integer
multiplication rather than the bit count of binary intersection.
Commit 7ccc093597daaa02070e9b850275292c59322b81 corrects the pairing.
All eleven workflows on that corrected commit passed, including
the Python and strict Lean steps in run 46270472420. This branch
descends from the repair. New verification remains independent.

## 1. Exact compact SU(2) Haar networks

Use SU(2) as the unit quaternions q=(q0,q1,q2,q3), with Haar
probability the rotation-invariant measure on the unit S^3.
A signed one-based link index means q or q^-1; the fundamental
character is twice the scalar part of the ordered quaternion
product. The engine checks that each word is a closed directed
walk in the actual open cubical graph. Products of traces are
gauge invariant. A spanning forest of their support graph may
be set to identity: by successive changes of vertex variables
and Haar invariance, the remaining independent edge variables
retain product Haar law. This is a classical tree-gauge argument,
not an approximate quadrature.

Expand the quaternion product using the signed multiplication
table for 1,i,j,k. Monomials store coordinate indices with
multiplicity. The exact Haar moment is zero if any exponent
is odd; for exponents 2a_i it is

    integral product q_i^(2a_i)
      = product (2a_i-1)!! / product_(j=0..sum a_i-1) (4+2j).

This follows from the normalized sphere integral or the
Gaussian radial factorization. Contraction eliminates one
link at a time. Terms are grouped by parity of its four
coordinate exponents, and only equal parity classes can
contribute to a two-factor contraction. The moment formula
then replaces the eliminated coordinates by exact rationals.
A deterministic cost heuristic orders contractions. Caps on
word length, number of traces, intermediate support and pair
work reject expensive networks rather than inventing results.
There is no polynomial-time complexity claim.

This engine integrates continuous-group matrix coefficients,
not a finite subgroup or sampled Haar measure. Tests include
the second and fourth fundamental character moments (1 and 2),
orientation reversal and the six-face cube network.

## 2. Four-dimensional positive character action

For each plaquette p use w(U_p)=1+c chi_1(U_p), with 0<=c<1/2.
Since |chi_1|<=2, every weight is strictly positive. This is a
positive truncated character action, NOT the exponential Wilson
action and not a weak-coupling approximation with controlled
continuum error. Expanding the product gives one fundamental
trace for each selected face. An edge of odd incidence forces
the integral to vanish by Haar invariance under q -> -q.
With additional trace insertions the parity boundary must
equal the boundary of their combined loop words.

The existing binary boundary engine enumerates exactly the
admissible coset of closed surfaces. For surface cardinality
at most the supplied cutoff (0..6) integrate each actual Haar
network. The omitted contribution with d inserted traces is
bounded by

    sum_(admissible |S|>cutoff) 2^d (2c)^|S|.

This is an absolute bound, not an assumption of positivity
of individual non-Abelian network coefficients. The partition
lower bound is also at least (1-2c)^P for P plaquettes.
Taking the interval quotient gives a valid trace expectation
enclosure; wide intervals do not prove a nonzero expectation.
Open unit boxes in dimensions 2..4 and boxes with one doubled
axis are supported. On the unit 4-cube the eight elementary
3-cube surfaces are the cardinality-six terms, each with Haar
coefficient 1/16. The low-order partition is therefore
1+c^6/2; all larger terms retain a rigorous tail, so this
is not the full partition function.

On the ordinary unit three-dimensional cube the only nonempty
closed mod-two surface is the six-face sphere. The network
contraction computes its value 1/16, giving the exact formulas

    Z=1+c^6/16,
    E chi_p=(c+c^5/16)/Z,
    E chi_p chi_q=(c^2+c^4/16)/Z  (p != q).

The single-face and two-face lower-order terms integrate to
one by independent Haar plaquette holonomies on their support.
The complementary terms are the full cube network. Hence

    Cov(chi_p,chi_q)=c^4(1-c^2)^2/(16 Z^2).

The checker computes the expectations by the network algorithm,
then checks these closed formulas. The positive covariance
excludes the independent-plaquette model for nonzero c.

## 3. Spatial blocking: rectangular holonomy moments

A doubled first axis supports a coarse edge formed by multiplying
two fine links. The rectangular Wilson holonomy is the ordered
product around the resulting two-plaquette rectangle, using six
fine edges. It is not the product of the two individual traces:
trace does not commute with group multiplication. The engine
constructs the directed rectangle and uses the parity expansion
with one or two copies of its trace, obtaining the first two
moments and explicit omitted-surface bounds. On the open planar
two-face strip both moments are exact, c^2/2 and 1. This also
follows from central convolution: the fundamental eigenvalue
is c/2 and the product holonomy has coefficient c^2/2.
The doubled four-dimensional box has additional admissible
surfaces and generally only interval moments. These are
actual coarse holonomy observables, not a reconstructed full
effective action or a multidimensional spatial RG flow.

## 4. Recoupled physical transfer on a spatial strip

On an open two-face strip in space use temporal density

    k(q)=1+a chi_1(q)+b chi_2(q), a,b>=0, 2a+3b<1.

The characters have dimensions two and three; central Haar
convolution has eigenvalues alpha=a/2 and beta=b/3 on their
matrix coefficients, one on constants and zero on all higher
sectors. Project onto gauge-invariant functions (Gauss law).
The product convolution K commutes with this projection.

The two oriented plaquette holonomies A,B can be based at the
shared edge with opposite traversal there. In tree gauge their
law under the reference measure is independent Haar. Write
P=tr A, Q=tr B, R=tr(AB) for the outer rectangle and X=P Q.
The two fundamental factors on the common edge decompose as
spin zero plus spin one. Conditional Haar integration of that
edge gives the singlet R/2, by fundamental matrix-coefficient
orthogonality. Thus X-R/2 is the pure spin-one channel.
The five orthogonal gauge-invariant functions

    1, P, Q, R, X-R/2

have squared norms 1,1,1,1,3/4. Their temporal convolution
eigenvalues are 1,alpha^4,alpha^4,alpha^6,alpha^6 beta.
The engine checks the Gram using exact two-quaternion moments.
The channel identification uses the classical SU(2) tensor
product rule and Haar orthogonality; the code does not derive
the full Peter-Weyl theorem.

The spatial weight is D=(1+s P)(1+s Q), 0<=s<1/2.
The computed spatial form M_ij=<f_i,D f_j> and the form
H_ij=<K f_i,D K f_j> are rational. H is the reflection form
with two temporal kernels around an intermediate spatial
weight. Verify PSD and the bounds (1-2s)^2 G <= M <=
(1+2s)^2 G by exact LDL-style checks. The five-dimensional
span need not be invariant under spatial multiplication;
these are restricted forms, not an exact five-state interacting
transfer. The actual positive finite-rank physical transfer is
K^(1/2) D K^(1/2), equivalent on its positive spectrum to the
usual symmetric transfer D^(1/2) K D^(1/2).

For the full strip, any nonconstant gauge-invariant representation
sector has at least four nontrivial edges: a vertex incident to
only one nontrivial irreducible cannot carry an invariant tensor,
so nontrivial support contains a cycle of length at least four.
Thus K on the orthogonal complement of constants has norm at most
q^4 for q=max(alpha,beta). The top transfer eigenvalue is at least
<1,D1>=1, by independent Haar plaquettes. The second eigenvalue
is at most (1+2s)^2 q^4 by the min-max principle with codimension
one test space. This gives the stated normalized finite-strip
excited-rate upper bound. There are null modes from character
truncation; no logarithm on the full null space is asserted.
This is a finite spatial graph strong-coupling spectral estimate,
not a physical continuum gap.

## 5. Verification and remaining gaps

Three engines, nine regression methods and six supporting Lean
contracts are added to strict pinned Lean 4.14.0 / Mathlib
4bbdccd9c5f862bf90ff12f0a9e2c8be032b9a84 replay, with warning and
sorryAx rejection. Lean verifies elementary positivity, covariance,
norm, tail and spectral arithmetic; it does not formalize Haar
integration, recoupling, min-max or the full geometric theory.
All seven TGA tracks retain zero canonical promotions. New CI
outcomes must be independently verified.

The full exponential Wilson action at weak coupling, higher
representation networks without resource caps, general spatial
blocking, uniform control as spatial volume and refinement grow,
asymptotic freedom, relativistic OS reconstruction, and the
four-dimensional non-Abelian continuum mass gap remain open
implementation obligations. No Millennium Prize proof is claimed.

Run:
    python -m unittest discover -s tests -p 'test_nonabelian_character_networks.py' -v

In the pinned Mathlib checkout:
    lake env lean -DwarningAsError=true /path/to/MathOS/formal/NonabelianCharacterNetworks.lean
