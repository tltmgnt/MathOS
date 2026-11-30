# Extensive polymers, exact chain decimation and planar SU(2) blocking

## 1. Local connected polymer criterion

On a finite simple graph of maximum degree D, a polymer P is a nonempty
connected set of vertices. Two polymers are incompatible if they overlap
or are joined by a graph edge. Let z(P) be signed real activity and b>1.
Define the marked anchored load
  L_x = sum_{P contains x} |z(P)| (3b)^|P|,
  eta = max_x L_x.
There is no restriction on sum_x L_x. If the maximum over x of the sum
of L_y over the closed graph neighborhood of x is <=1, then for every P,
  sum_{Q incompatible with P} |z(Q)| b^|Q| exp(|Q|) <= |P|.
Indeed every incompatible Q contains a vertex in the closed neighborhood
of some x in P, and exp(1)<3. In particular (D+1) eta<=1 suffices.

The Kotecky-Preiss cluster theorem with size function a(P)=|P| applies
to the marked activities. In the absolutely convergent cluster expansion,
the sum of absolute cluster contributions containing a specified polymer,
counted with multiplicity, is bounded by |z(P)| b^|P| exp(|P|).
Summing this rooted bound over P overcounts every nonempty cluster at
least once. Consequently the absolute cluster sum at marked activities
is <= sum_P |z(P)|(3b)^|P| <= sum_x L_x <= N eta.
A cluster of total support size n (counting multiplicities of all
polymers, not union size) is multiplied by b^n. Thus truncating the
ordinary log partition after total size K has absolute error
  <= b^(-K-1) sum_x L_x,
and pressure per site has error <= eta b^(-K-1), independent of volume.
For signed activities, the logarithm is the real branch continued
from zero activity, since KP guarantees nonvanishing on the marked
polydisc and the partition is real and starts positive.

Uniform criterion: the number of connected size-k vertex sets
containing a fixed vertex is at most max(1,D)^(2(k-1)). Choose a
deterministic rooted spanning tree in each set and traverse each tree
edge twice; the resulting walk visits exactly that set, giving an
injection into walks of length 2(k-1). If |z(P)|<=r^|P| then
  eta <= 3br / (1-max(1,D)^2 3br),
provided the geometric denominator is positive. This bound is uniform
over all finite graphs with that degree constraint. It does not assert
that physical continuum polymers satisfy the required activity estimate.

## 2. Finite exact cluster replay

For a vertex subset S, form the polynomial Z_S(t) of compatible
polymer families with each z(P) replaced by z(P)t^|P|. For a chosen
root vertex x in S, either it is uncovered or exactly one selected
polymer contains it:
  Z_S=Z_(S minus x)+sum_{P contains x, P subset S}
      z(P)t^|P| Z_(S minus closed-neighborhood(P)).
The base case is Z_empty=1. Recurrence is exact rational arithmetic
and capped at 14 vertices; the local criterion is not capped at 14.
For Z(t)=1+sum a_n t^n and log Z(t)=sum l_n t^n,
  l_n=a_n-sum_{j=1}^{n-1}(j/n)l_j a_(n-j),
by differentiating the formal identity Z'=Z(log Z)'.
The output is a formal logarithm even when KP fails; only the
successful criterion supplies a certified tail at t=1.
The pressure approximation controls cluster size, not boundary effects
between different graphs. A thermodynamic limit needs further assumptions
such as translation invariance and an appropriate exhaustion.

## 3. Exact extensive nonlinear chain reblocking

For an open zero-field Ising chain, use normalized reference counting
measure and edge factors 1+t_i s_i s_(i+1), |t_i|<1.
Averaging the middle spin y gives the identity
  (1/2) sum_{y=+-1}(1+a x y)(1+b y z)=1+ab x z.
All odd interior spins are conditionally independent in this operation,
so pairing consecutive edges and integrating their common vertices
produces exactly the coarse chain with t'_i=t_(2i)t_(2i+1).
Require an even bond count at every requested scale. The partition
under normalized counting measure remains 1 (eliminate leaves).
Spin inversion preserves zero external field.
Let q=max_i |t_i|. Then q'<=q^2. For weighted anchored edge norm
eta=max_x sum_{i incident x}|t_i| w^2, the coarse vertex uses at most
the two original incident edges, each multiplied by a partner of
magnitude <=q; hence eta'<=q eta. After j uniform steps the maximum
coupling is <=q_0^(2^j). This needs only local |t_i|<1, not global
smallness; the actual anchored norm may exceed 1. No general
higher-dimensional spin or polymer reblocking is asserted.

## 4. Separate unbounded-field regulator

For a product of even m-strongly-convex one-site reference laws and
bounded pair actions |V_ij|<=J on a graph of degree <=D, the conditional
density at site i relative to its reference is exp(-sum V_ij) divided
by its reference integral. The numerator is <=exp(DJ), the denominator
>=exp(-DJ), so the density ratio is <=exp(2DJ) uniformly in the
neighbor values. The reference tail is <=2 exp(-m R^2/2) by the
tilted Brascamp-Lieb variance bound and Chernoff. Thus
  P(|X_i|>=R) <= min(1,2 exp(2DJ-mR^2/2)).
This is volume independent for each coordinate. It is not a regulator
propagation theorem for generated unbounded multiscale interactions;
an extensive union bound may grow with volume.

## 5. Gauge-covariant transport and planar strip reblocking

For oriented links U_xy in SU(2), vertex gauge transformation is
U_xy -> g_x U_xy g_y^-1. The product along a path transforms as
  U_(x0...xk) -> g_x0 U_(x0...xk) g_xk^-1
by cancellation of every internal gauge factor. A closed path trace
is invariant. The engine replays this exactly on rational unit
quaternions, including inverse-oriented links. The identity itself
holds for all group elements, not just rational points.

Consider an open one-row planar strip of plaquettes with product
central weights relative to independent Haar links. Fix a spanning
tree of horizontal edges and the leftmost vertical edge to identity.
Haar invariance leaves independent vertical link variables, and
successive increments V_(i+1) V_i^-1 are independent Haar by the
triangular change of variables. The normalized plaquette action
tilts each increment separately by
  W_i(g)=1+sum_{n>=1} a_(i,n) chi_n(g)/(n+1).
If the local weighted norm eta_i=sum |a_(i,n)|w^n<1, w>=1, each
density is positive with Haar integral 1. No global smallness is
required. A pair of plaquettes yields a rectangular holonomy equal
in this gauge to the ordered product of its two independent increments.
Its density is the central convolution of the original densities.
Schur orthogonality gives chi_n*chi_m=delta_nm chi_n/(n+1),
so for normalized characters the exact update is
  a'_n = a_n b_n/(n+1)^2.
Disjoint pairs are independent; iterating gives the full joint
coarse plaquette density in the strip axial gauge, not just moments.
If eta=max_i eta_i then
  eta'<=eta^2/(4w)
because (n+1)^2 w^n >=4w for n>=1.
This is an actual local character contraction on a planar strip.
A general 3D/4D link-plaquette blocking would have shared surfaces,
Bianchi constraints and generated many-body interactions; none of
these are reduced to independent increments by this benchmark.

## 6. Remaining obligations

The KP theorem, Brascamp-Lieb and Schur orthogonality are classical
analytic inputs, documented rather than fully formalized in Lean.
Lean contracts replay algebraic local budget, spin decimation,
character denominator, path covariance and regulator comparisons.
Counterterm tuning remains conditional as in SPATIAL_WILSONIAN_RG.md:
the present exact maps have no derived relevant mass counterterm
for a physical continuum trajectory. No general irrelevant-sector
spectral projection, unbounded interacting polymer contraction,
field-theory Borel summability, continuum gauge limit or physical
Yang-Mills mass gap is certified. No canonical Millennium claim
is promoted.
