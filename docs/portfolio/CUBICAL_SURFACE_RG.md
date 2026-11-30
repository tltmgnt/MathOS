# Cubical surface clusters and shared-link SU(2) elimination

## Scope and normalization

Consider independent normalized Haar measures on links of a finite open
hypercubic box in dimension d=2,3,4, with positive plaquette weights
W_p=1+t tr(U_p)/2, 0<=t<1. This is a truncated fundamental-character
action, not the exponential Wilson action. Earlier code using 1+c tr(U_p)
has t=2c. The bounds below are uniform in finite box size.

## 1. Derivation of the surface polymer criterion

Expand the product of W_p into selected plaquette subsets. Connect
plaquettes when they share a link. Components on this dependency graph
use disjoint sets of independent Haar variables, so their integrals
factor exactly. Hence Z is a hard-core connected polymer gas, where
compatibility means neither overlap nor shared link. The polymer weight
z(P) is t^|P| times the Haar integral of normalized fundamental traces.
Since each trace has magnitude <=1, |z(P)|<=t^|P|. Center invariance on
each link also implies that the weight vanishes unless the mod-two
boundary of P is zero. No converse is assumed: parity alone does not
evaluate a non-Abelian Haar integral.

A link belongs to at most 2(d-1) plaquettes. Every plaquette has four
links, so its adjacency degree is at most D=4(2d-3).
By EXTENSIVE_POLYMER_RG.md the marked anchored norm is bounded by
eta=3bt/(1-3bt D^2) for b>1 and positive denominator. The KP condition
(D+1) eta<=1 follows when
  t <= 1/[3b(D^2+D+1)].
The marked absolutely convergent log-partition expansion consequently
has pressure per plaquette error at most eta b^(-K-1) after truncating
at total polymer size K (multiplicities counted). This uses derived
microscopic activities rather than assuming an abstract polymer bound.

## 2. Strong-coupling Wilson rectangle bound

Let C be a simple axis-aligned a by c rectangle of fine lattice links,
L=2(a+c) and A=ac. Insert the normalized fundamental trace of its
holonomy into the plaquette expansion. Let T be the set of plaquettes
touching its links, |T|<=M=2(d-1)L.

In any selected plaquette subset, separate the components touching T
from the others. Denote the union of the touching components by P.
For a fixed P the remaining components give exactly the partition Z_R
of polymers avoiding T and the closed plaquette neighborhood of P.
The source integral over P and the Wilson links is bounded in
absolute value by t^|P|. Center invariance of every link implies
partial P=C over F2 whenever this integral is nonzero, because the
other components use disjoint links. Project the cubical chain onto
the rectangle's coordinate plane: transverse plaquettes map to zero
and projection commutes with boundary over F2. In a finite planar
rectangle the unique filling of the projected cycle is its interior,
so |P|>=A. This is a lower bound on plaquette count, not a statement
about a unique minimal surface in higher dimensions.

Under KP, the absolute cluster sum containing a prescribed polymer
is at most |z(Q)| exp(|Q|) (rooted bound with multiplicities), and
the sum of these bounds for Q touching a plaquette x is <=eta.
Removing the excluded polymers from the gas changes log Z by at
most the absolute sum of clusters containing an excluded polymer.
Thus
  |Z_R/Z| <= exp(eta[M+(D+1)|P|]) <= exp(M eta+|P|).
Here both partition functions are nonzero by KP; real weights give
the positive branch. The restriction to allowed polymers only
decreases the majorant.

Sum over all P with components touching T, overcounting by arbitrary
subsets of connected polymers touching T. Mark each selected face
with b and use |P|>=A to extract b^-A. Each component Q costs at most
(b e t)^|Q| <= (3 b t)^|Q|. The sum of these costs over all connected
Q touching T is <=M eta by the same connected-set counting bound
(which does not require nonzero closed-surface weights). The sum
over arbitrary subsets is at most exp(M eta). Combining estimates,
  |E tr(U_C)/2| <= min(1, exp(2M eta) b^-A).
At t=0 it vanishes by independent Haar. The implemented rational
exponential enclosure is outward-rounded. This establishes an
area-perimeter bound for strong coupling, not a spectral-gap theorem.
The continuum limit requires a different coupling regime and
Osterwalder-Schrader reconstruction and scaling estimates.

## 3. Exact shared-link integration

Use unit quaternions for SU(2). A positive oriented link q and each
three-edge staple s_i from the same initial vertex to the same final
vertex give normalized plaquette trace Re(q s_i^-1)=<q,s_i>.
For a link shared by n<=6 plaquettes the exact marginal factor is
  F(s)=int_{S^3} prod_i (1+t_i <q,s_i>) dHaar(q).
All odd orders vanish. For a subset I of 2k distinct indices,
  E prod_{i in I} <q,s_i> =
  sum_{pairings of I} prod_{(i,j)} <s_i,s_j> /
  [4*6*...*(4+2(k-1))].
This follows by writing a standard four-dimensional Gaussian as
an independent radial variable and uniform direction, using Wick
pairing and its radial even moment. The engine computes every
subset through order six exactly using rational unit quaternions.
Each Gram entry is a normalized closed-loop trace: s_i s_j^-1
transforms by conjugation at the initial vertex. Products of Gram
entries are generated multi-loop interactions, not independent
single-plaquette factors.

The pair term is sum_{i<j} t_i t_j <s_i,s_j>/4.
The sum of all order >=4 bounds is H; the sum of all nonconstant
absolute bounds is eta_link. The bounds use the number of pairings
(2k-1)!! and |<s_i,s_j>|<=1. Globally F is between
prod_i(1-|t_i|) and prod_i(1+|t_i|). If eta_link<1, then
  |-log F + pair term| <= H + eta_link^2/[2(1-eta_link)].
This is a uniform pointwise error in the effective action after one
elimination, not a proof that the pair term closes under further RG.
For example, at four incident faces the quartic contribution is
t_1 t_2 t_3 t_4 (g_12 g_34+g_13 g_24+g_14 g_23)/24.

The cubical batch evaluator constructs every actual positive or
negative transverse staple on a box. It rejects targets sharing a
plaquette, so conditional integration over all chosen links
factorizes exactly into their star factors even if retained links
are shared. The untouched microscopic factors remain in the
marginal action. Summing the per-star action errors bounds the
total error; it is not a scale-uniform local norm for repeated
generated interactions. In a 4D interior star there are six faces.

## 4. Ordered non-Abelian cube identity

Label cube vertices by coordinate bits and use the six shortest
body-diagonal paths with axis orders given by permutations of 012.
For two paths a,b differing by an adjacent swap, their ratio
T_a T_b^-1 is the corresponding plaquette holonomy transported
to the initial vertex (the common suffix cancels). The routes
012 -> 102 -> 120 -> 210 and 012 -> 021 -> 201 -> 210 use the six
distinct cube faces. Multiplying ratios along either route gives
T_012 T_210^-1 by cancellation. This is an ordered non-Abelian
cube identity on based face holonomies, not a commutative product
of untransported plaquette variables. The code checks both routes
on arbitrary rational unit-quaternion link data; the group identity
holds for all group elements.

## 5. Verification and remaining obligations

The exact rational engines and regression cases are accompanied by
Lean contracts for incidence arithmetic, KP cap, group cancellation,
pair estimates and area marking. KP convergence, Gaussian moment
pairing, Haar invariance and the planar chain projection argument
are documented classical dependencies, not end-to-end Lean proofs.
The explicit strong-coupling cap cannot be extrapolated to the
physical weak-coupling continuum trajectory. No uniform nonlinear
multiscale gauge coupling recursion, physical spectral gap,
field-theory Borel summability, or canonical Millennium proof is
established. All canonical promotions remain zero.
