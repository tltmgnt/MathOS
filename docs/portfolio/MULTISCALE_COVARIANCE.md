# Multiscale covariance and uniform long-range localization removal

## Audit and scope

PR #491 passed all eleven workflows, including the Python regressions
and strict Lean replay in run 46316516281. It was merged into its
base branch at 18c6883449c6b3bf7601fdee4c7bf33dcb3aef6a, which is
the starting point of this milestone.

There are two distinct models. The previous local Wick-quartic
model retains a fixed finite spatial noise radius. Its sufficient
weak-coupling cap deteriorates with that radius. Here a different,
bounded interaction of the unit-square smeared field admits a
long-range Gaussian tree expansion at a coupling independent of
radius. This is a nontrivial interacting continuum benchmark,
not a proof for the previous quartic action, an unsmeared vertex
operator theory, or Yang-Mills. The smearing is kept fixed.

## 1. Independent positive covariance layers

Use the massive plane covariance
C(x)=integral_0^infinity exp(-mu*t) p_t(x) dt,
p_t(x)=(4*pi*t)^(-1) exp(-|x|^2/(4*t)), mu>0.
The white-noise realization uses the kernel exp(-mu*t/2) p_(t/2).
Restricting t to disjoint dyadic intervals [2^j,2^(j+1)]
gives independent Gaussian layers with positive-definite
covariances and nonnegative kernels. Their L1 masses are exactly

    (exp(-mu*2^j)-exp(-mu*2^(j+1)))/mu.

The implementation encloses these masses by rational interval
arithmetic and separately evaluates the retained interval mass.
For smearing f equal to the indicator of a centered unit square,
||f||_1=||f||_2=1. The omitted short-time covariance of its pairing
is at most epsilon by convolution contraction in L2, and the
long-time covariance L1 tail is exp(-mu*T)/mu.

For finite-range approximations multiply each heat kernel in the
white-noise representation by 1_(|x-y|<=R) before forming its
covariance. Each truncated layer is positive definite, independent
across heat bands, and supported within distance 2R before smearing.
The full (untruncated) dyadic heat layers are not finite range.
Spatial kernel annuli within one heat interval are not asserted
to generate independent fields. In particular, C-C_R need not
be positive definite, although it is pointwise nonnegative.

## 2. Weighted long-range bounds

Write Y_x=phi(f_x) with f_x the translate of the unit-square indicator.
Its stationary covariance K is C convolved with f and its reflection.
The definition of Y uses the L2 extension of the Gaussian pairing,
not pointwise field evaluation. The same construction defines
K_R and arbitrary heat-band truncations. All these kernels are
positive definite and pointwise nonnegative.

Set alpha=min(1,mu)/4. The Gaussian heat kernel satisfies

    integral exp(beta*|x|_1) p_t(x) dx <= 4 exp(2 beta^2 t),

by summing over the four choices of signs. At beta=2 alpha,
8 alpha^2<=mu/2, so the weighted C L1 norm is <=8/mu.
Smearing has difference support in [-1,1]^2 and unit mass;
its convolution kernel is bounded by one. Thus both the
weighted L1 and weighted supremum norms of K are <=B=16/mu
at exponent alpha, using exp(2 alpha)<=2. These bounds hold
for every localized and heat-time truncated covariance too.

The L1 difference of full and radius-truncated unsmeared covariance
is bounded by

    2 integral exp(-mu*t) exp(-R^2/(2t)) dt
    <= (4/mu) exp(-rho R), rho=min(1,mu)/2.

Split at t=R. The omitted L1 mass of p_(t/2) is exactly
exp(-R^2/(2t)); the first inequality is a convolution telescoping
bound. After smearing, both the L1 and supremum differences obey
the same bound delta. They also obey 1/mu by domination.
For the weighted L1 difference use Cauchy-Schwarz with the
nonnegative difference measure and the full 2 alpha bound.
Including the smearing factor yields <=B exp(-rho R/2).
The smeared finite-range covariance vanishes beyond l1 distance
4R+2, a conservative bound using |x|_1<=2|x|_2.
The code uses outward exponential enclosures, including their
rounding floor; it does not identify rounded bounds with zero.

## 3. A bounded long-range interacting model

For a finite measurable volume Lambda, use the probability law

    dP_Lambda = exp(lambda integral_Lambda cos(Y_x) dx)
                / Z_Lambda * dP_Gaussian,

lambda>=0. The same formula applies to the truncated references.
The interaction is spatially smeared and bounded. It is invariant
under translations for uniform lambda, but the square smearing
and truncations are not assumed Euclidean rotation or reflection
positive regularizations. The partition is strictly positive for
real lambda.

For real charges |s_i|<=1, the connected cumulant of the Gaussian
vertex observables exp(i s_i Y_(x_i)) is bounded by

    |kappa_m| <= sum_(trees T on m labels) product_(ij in T) |K(x_i-x_j)|.

For m=1 the right side is one. This follows from the classical
Brydges-Kennedy-Abdesselam-Rivasseau forest formula applied to
the Gaussian moment exp(-1/2 sum_ij s_i s_j K_ij u_ij).
The forest interpolation has diagonal entries one and off-diagonal
entries given by the minimum edge parameter along a tree path,
or zero for disconnected labels. Such matrices are positive
semidefinite (integral of block-equivalence matrices), so the
Schur product with the Gaussian covariance is positive semidefinite.
Every edge derivative contributes -s_i s_j K_ij, and the remaining
Gaussian exponential has modulus at most one. The connected
part is exactly the sum over trees. This proof does not require
a positivity assumption on signed connected cumulants.
Cosines are averages of charges +1 and -1, hence the same bound
holds with any number of cosine insertions.

For pressure, fixing one vertex and integrating the remaining
m-1 along a tree gives at most B^(m-1). Cayley's formula and
m! >= (m/e)^m, e<3, give m^(m-2)/m! <=3^m (with the
singleton interpreted separately). The pressure coefficient at
order m is bounded by 3 lambda q^(m-1), q=3 lambda B.
Thus

    lambda <= 1/(6B) = mu/96

is an explicit positive sufficient coupling cap, independent of
localization radius, heat cutoffs, and volume. The log-partition
series converges absolutely, uniformly per unit volume, for q<=1/2.
For each finite volume equality with the analytic log partition
near zero follows from the cumulant expansion. Exponentiating
the convergent series and applying analytic uniqueness extends
the identity throughout the disk q<1, so no unproved global
log branch is assumed. For real lambda it is the real logarithm.
The pressure per unit area converges along expanding squares:
each anchored finite-order coefficient is integrable, boundary
fractions tend to zero for fixed relative coordinates, and the
geometric majorant controls the sum. Its absolute value is
bounded by 3 lambda/(1-q).

## 4. Rooted correlations and exhaustion

For an insertion exp(i s Y_x), |s|<=1, normalized expectation
has a cumulant series with n interaction vertices and one fixed
root, coefficient 1/n!. This follows by differentiating a
linear source in the log generating function. The tree count
(n+1)^(n-1)/n! is <=3^(n+1); after integration each term
is bounded by 3 q^n, including n=0. The code returns its
geometric remainder after a specified retained order.

For two fixed roots x,y, cut one edge on their unique tree
path, apply the weighted supremum bound to that edge, and
integrate the two rooted components using weighted L1 bounds.
The sum of l1 lengths along the path is at least |x-y|_1.
With n interaction vertices this costs at most
B^(n+1) exp(-alpha |x-y|_1). Since
(n+2)^n/n! <=3^(n+2), the connected correlation series is bounded
by 9 B exp(-alpha |x-y|_1)/(1-q). This is the bilinear connected
correlation; conjugation can be implemented by reversing a charge.
A tail after order M is at most this bound times q^(M+1).
Actual finite-order coefficients are not numerically integrated
by this module: the implementation evaluates the analytic bounds.

If a changed or deleted exterior interaction is at l1 distance
at least d from the root, any affected tree reaches that distance.
Assign the exponential weight to its edges and use the same
integrated bound. Deletion from a larger domain costs at most
3q exp(-alpha d)/(1-q), and comparison of two exhaustions which
agree near the root costs at most twice this bound. This describes
free perturbation exhaustions, not arbitrary conditioned boundary
values. These estimates also apply to the infinite-volume limit.

For completeness, the characteristic-functional limit can be
constructed for real Schwartz tests g, with root exp(i phi(g)).
Its cross covariance against Y_x has L1 norm at most
||g||_1/mu, by convolution. For any fixed g replace each
root-incident factor by this bound when integrating leaves;
if this norm exceeds B, split the root charge by writing
g=s h with ||h||_1<=1 and use a characteristic root with
arbitrary charge s. A direct root-degree estimate avoids a
smallness assumption on g: for n interaction vertices and
root degree k, the number of labeled trees is
binom(n-1,k-1) n^(n-k), by the Prufer sequence. The integrated
coefficient is bounded by B^(n-k) M^k, M=||g||_1/mu.
Summing over k gives M(nB+M)^(n-1) (n>=1).
For fixed M, (1+M/(nB))^n<=exp(M/B), so the rooted series
still has a geometric majorant at the same q. The n=0 term
is the free characteristic function. For each finite tree,
dominated convergence holds under domain exhaustion, heat
cutoff removal and localization removal; integrable tree
majorants use the full covariance or its convolution against
|g|, with the same norms. The interpolation Gaussian factors
converge as well. This gives a limiting characteristic functional,
positive definite by finite-volume limits. At g tending to zero
in Schwartz topology the n>=1 sum tends to zero, by the
root-degree estimate with M<=B, while the free term tends
to one by the L2 covariance bound. Continuity at zero and
the classical Bochner-Minlos theorem supply a probability
measure on tempered distributions. This is the homogeneous
free-exhaustion thermodynamic limit for the bounded smeared
model at fixed coupling. No arbitrary-boundary uniqueness,
relativistic OS reconstruction or local unsmeared interaction
is inferred. The code reports single and double vertex bounds;
the general characteristic-functional argument is documented,
not an executable Minlos formalization.

## 5. Quantitative localization removal

Consider the full and spatially truncated smeared covariances.
The L1 and supremum difference are at most delta from section 2.
In each tree-integral cumulant compare the product of edge
factors by telescoping. For n edges and one root this costs
at most n delta B^(n-1). The Gaussian interpolation factor
difference is bounded by (n+1)^2 delta/2, using that both
quadratic forms are nonnegative and exp(-x) is 1-Lipschitz
on x>=0. Hence the one-root normalized expectation error is
at most

    3 delta sum_(n>=0) q^n [n/B+(n+1)^2/2].

This is uniform over finite volumes, and passes to exhaustion.
For pressure use m=n+1 vertices and the majorant
3 lambda q^n; the identical bracket gives an error bounded by
lambda times the previous expression. Evaluate the sums exactly:

    S0=1/(1-q),
    S1=q/(1-q)^2,
    S2=q(1+q)/(1-q)^3,
    error_root<=3 delta [S1/B+(S2+2 S1+S0)/2].

The code caps the root error by two. Thus the radius can tend
to infinity at a fixed strictly positive coupling within the
sufficient cap. This removes the spatial localization for the
bounded smeared interaction, with no claim that the quartic
interaction or an unsmeared limit is controlled. There is no
running physical mass or gauge renormalization derived here.

## 6. Quartic range diagnostic

The previous fixed-range quartic criterion uses p=(2R+2)^2
colors, D=(4R+3)^2-1, Vp=(2p-1)^2*24*(4+1/mu)^4.
Its sufficient cap is no greater than

    1/[288 (D+1)^2 Vp].

This upper bound is in turn at most

    1/[288*256*16*24*(4+1/mu)^4 R^8].

For R<=4 the diagnostic also replays the actual previous cap.
For larger R it evaluates the extrapolated degree/color
sufficient bound, not a previously supported numeric radius.
At any fixed positive coupling this sufficient criterion must
eventually fail. This is an obstruction to that proof strategy,
not an impossibility theorem for quartic field theory.
An actual radius-uniform Wick-quartic expansion remains open
in MathOS.

## Verification

Three modules, nine regression methods, six elementary Lean
contracts and seven-track TGA fingerprints are integrated
into pinned Mathlib strict warning and sorryAx rejection.
Classical Gaussian, BKAR, Cayley, and Bochner-Minlos results
remain dependencies. The Lean file verifies supporting
arithmetic, not the full forest formula or measure construction.
No canonical claim is promoted; no physical mass gap or
Millennium Prize proof is claimed.

Run:
    python -m unittest discover -s tests -p 'test_multiscale_covariance.py' -v
