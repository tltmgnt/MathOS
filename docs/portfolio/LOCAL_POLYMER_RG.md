# Extensive local polymer bounds and gauge-equivariant path blocking

## Scope and exact covariance construction

This follows SPATIAL_WILSONIAN_RG.md, replacing its globally small
bounded Fourier activity requirement with a local polymer criterion for
a restricted but spatially extensive model. On a finite lattice set V,
each Gaussian shell is a sum of rank-one covariances v aa^T with v>=0.
The support diameter of a is bounded by the declared shell range.
Independent shells add their covariances exactly, including singular
ones. This certifies PSD and finite range, not a decomposition of an
arbitrary physical Green function.

For arbitrary real background phi define
Z(V)=E prod_{i in V}(1+epsilon cos(phi_i+X_i)), 0<=epsilon<1.
The Gaussian dependency graph G has an edge whenever C_ij != 0.
For any subset S, the expectation of the product of cosines factors
over its graph-connected components (uncorrelated Gaussian blocks
are independent). Expansion of the product therefore gives exactly
a hard-core polymer gas: polymers are nonempty connected sets S,
activity z(S)=epsilon^|S| E prod_{i in S} cos(phi_i+X_i);
two polymers are incompatible if they overlap or share a graph edge.
In particular |z(S)|<=epsilon^|S| uniformly in phi.

## Local Kotecky-Preiss majorant

Let Delta be the maximum graph degree, D=max(1,Delta), and w>1.
The number of connected sets of cardinality n containing a given vertex
is <=D^(2n-2): choose a deterministic rooted spanning tree and its
depth-first walk of length 2(n-1); the visited set recovers the set.
For Delta=0 only singletons occur and the same upper bound is valid.
Incompatibility with S implies intersection with the closed
neighborhood of S of cardinality at most (Delta+1)|S|.

With a(S)=|S|/2 and weighted activities w^|S| z(S), use
exp(1/2)<2 and r=2*w*epsilon. The KP sufficient condition is
D^2*r<1 and (Delta+1)*r/(1-D^2*r)<=1/2.
The classical absolute cluster expansion then converges, uniformly in
total volume at fixed degree and coupling. This is a local
smallness criterion; global activity may grow with volume.
For clusters whose union contains root i, the weighted absolute sum
is <=a({i})=1/2, since every such cluster is incompatible with the
test singleton. The omitted total-size >K contribution is <=
(1/2)*w^(-K-1), including polymer multiplicity in total size.

## Actual rooted increment, locality and interval replay

The increment log Z(V)-log Z(V minus {i}) retains exactly clusters
whose union contains i. Each cluster union is connected and its
cardinality is at most its total size. Thus through order K the
increment depends only on the graph ball of radius K-1 around i.
Compute Z_B(z)=E prod_{j in B}(1+z*epsilon*cos(phi_j+X_j))
for B the ball and for B minus i, through degree K. The coefficients
of log Z_B satisfy, with Z_0=1 and L_0=0,
k L_k = k Z_k - sum_{j=1}^{k-1} j L_j Z_{k-j}.
The finite Fourier identity
E prod cos(phi_j+X_j)=2^(-|S|) sum_{sigma in {+-1}^S}
cos(sum sigma_j phi_j) exp(-sigma^T C_S sigma/2)
is evaluated with rational outward interval arithmetic. Subtract
the two formal log series and widen the sum at z=1 by the KP tail.
No global partition function evaluation or unverified quadrature is
needed. Telescoping rooted increments over an ordering of sites gives
log Z(V); hence an average per-site truncation error has the same
bound (plus numerical widths). The implementation exposes the rooted
increment rather than an automated pressure summation. The local
enumeration cap (16 sites, order 8) is computational, not analytic.

For real backgrounds and real directions h with max |h_i|<=1,
complex |z|<=1/2 gives |cos(phi_i+X_i+z h_i)|<2. Applying the
same KP criterion with 2*epsilon gives a uniform analytic tail on
this disk. Cauchy's derivative estimate bounds the j-th directional
derivative of the omitted increment by j! 2^j/(2*w^(K+1)).
This controls errors in local mass/quartic derivative extraction,
not a full running coupling or irrelevant-operator contraction.

## SU(2) algebraic blocking

Rational unit quaternions are an exact subgroup representation of
SU(2). For path v_0,...,v_n, multiply ordered link variables, using
inverses for reverse traversal. Under U_uv -> g_u U_uv g_v^-1,
all internal gauge factors cancel, leaving
W -> g_{v_0} W g_{v_n}^-1.
For a closed path this is conjugation, so normalized Wilson trace
(the real quaternion component) is invariant. The engine checks
actual exact link products and transformed products, not merely
a symbolic gauge label. This is gauge-equivariant path blocking,
not integration of the gauge measure or a continuum gauge RG.

## Verification and limitations

Python replay: python -m unittest discover -s tests -p 'test_local_polymer_rg.py' -v
Lean: formal/LocalPolymerRG.lean (arithmetic and abstract group contracts).
Classical Gaussian independence, Fourier identities, connected graph
counting, the Kotecky-Preiss theorem and Cauchy's estimate are documented
analytic/combinatorial dependencies outside the Lean contracts.

The model is bounded periodic, not unbounded local Wick quartic.
The criterion needs a bounded dependency degree; it does not remain
uniform automatically for shells with growing range or under lattice
refinement. No physical covariance decomposition, extensive nonlinear
RG map contraction, continuum counterterm trajectory, spatial gauge
measure RG or Yang-Mills mass gap follows. Seven research tracks
register scoped optional infrastructure with zero canonical promotions.
