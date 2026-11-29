# Many-body continuum polymers and thermodynamic stability at fixed localization

## Audit and scope

PR #487 passed all eleven workflows including the strict Lean and Python
steps in run 46314957263. It was merged into its base PR #483; this branch
starts at the resulting head b5f6c7893124261957520ab1aacfc117785c7f5e.
That combined head was still running CI at initial audit.

The model below is a continuum distribution-valued scalar field with
a fixed spatially truncated heat-kernel reference. Unlike the two-block
result it permits arbitrarily many interacting cells at fixed positive
weak coupling. It does NOT remove the finite dependence radius, prove
the homogeneous massive-resolvent Phi4_2 model, or establish a physical
Hamiltonian mass gap.

## 1. Finite-dependence continuum reference and local interactions

For squared mass mu>0 and integer radius R>=1, use the white-noise
coupling of plane_wick_local, multiplying p_(t/2)(x-y) by the
indicator |x-y|<=R in its heat-kernel representation. The heat-time
cutoff e may be removed; local Wick quartics converge in L2 and
all finite Lp by Gaussian hypercontractivity. Use ordinary Lebesgue
measure and partition the plane into half-open unit square cells
indexed by i in Z^2. Let V_i be the integral of the local fourth Wick
polynomial against a nonnegative test <=1 supported in cell i,
with the actual truncated reference variance at each heat cutoff.
The tests may be identical translates (required for pressure).
Every V_i has mean zero. This permits a genuine local interaction
on every cell; for example take the indicator of the cell.

Each cell field depends only on white noise within spatial distance
R of that cell, at all heat times. Two collections of cells with no
edge between them in the graph defined by

    i adjacent j iff 0 < ||i-j||_infty <= J=2R+1

have disjoint noise supports, so their joint variables are independent.
The maximum degree is D=(2J+1)^2-1, and coloring by both coordinates
modulo J+1 gives p=(J+1)^2 colors of mutually independent cells.
For functions Y_i measurable on the respective cell noise
neighborhoods, Holder across color classes gives

    E product_i |Y_i| <= product_i ||Y_i||_p.

Indeed within each color the p-th moments factor. The graph bounds
are conservative and include possible tangent neighborhoods.

For a finite set Lambda, use the actual probability density
product_(i in Lambda) W_i/Z_Lambda, W_i=exp(-lambda_i V_i).
All lambda_i are nonnegative and at most the supplied coupling cap.
The same construction works at any common heat cutoff and at its
limit. Integrability for arbitrary finite Lambda follows from
coloring and uniform single-cell moment bounds below. Jensen gives
Z_Lambda>=1, as the sum of centered local interactions has mean zero.

## 2. A rational sufficient weak-coupling criterion

The local plane covariance satisfies ||C_R||_4<=A=4+1/mu, uniformly
in heat cutoff and R. Wick pairing bounds ||V_i||_2^2<=4! A^4.
Use V2=max(1,4! A^4) as a conservative norm bound and
Vp=(2p-1)^2 V2 as an L^(2p) bound by hypercontractivity.

Reuse the local Nelson tail proof with S=1. Search K>=16 by doubling
until 8 C K^6 2^-K<=1/2, where C is the local quartic cutoff
norm constant. The uniform tail for k>=K is
P(V_i<-U_k)<=2^(-2k^3), U_k=12(8k+1/mu)^2.
If 2p lambda<=1/U_(K+1), then 2p lambda U_K<=1 and
2p lambda U_(k+1)<=k^3/2 for all k>=K. For the latter, the
ratio U_(k+1)/k^3 decreases for positive k, and K>=16.
The tail sum then gives E exp(2p lambda (V_i)_-)<=e+1<4.
In particular ||W_i||_(2p)<=4. The mean-value inequality
and Holder give

    ||W_i-1||_p <= 4 lambda Vp = eta.

Let b=1/[36(D+1)^2] and choose the sufficient cap
min(1/[2p U_(K+1)], b/[8 Vp]); then eta<=b/2.
This is strictly positive but extremely conservative.
It depends on R; it is not a fixed positive coupling estimate
uniform as R tends to infinity. The engine computes all constants
rationally, and refuses downstream certificates if the criterion fails.

## 3. Exact polymer identity and weighted KP convergence

Expand the finite product of (1+f_i), where f_i=W_i-1.
A subset of activated cells decomposes uniquely into graph-connected
components. Components with no edge between them have independent
noise. Thus the partition is exactly a hard-core polymer partition
with polymer gamma a finite nonempty connected vertex set,
activity w(gamma)=E product_(i in gamma) f_i, and compatibility
meaning disjoint and nonadjacent. Coloring gives
|w(gamma)|<=eta^|gamma|<=b^|gamma|. No positivity of individual
activities is assumed.

A connected k-vertex set containing a given vertex has at most
D^(2(k-1)) possible encodings by a deterministic depth-first walk
of a spanning tree. Since exp(2k)<=9^k, the weighted anchored sum
is at most

    S0=9 b/(1-9 b D^2).

The denominator is positive and (D+1) S0<=1. A polymer of size k
has at most (D+1)k vertices in its closed graph neighborhood.
Therefore the classical Kotecky-Preiss condition holds with size
function a(gamma)=|gamma| and an additional exponential weight
exp(|gamma|). Use the weighted KP theorem (equivalently apply
ordinary KP to activities multiplied by exp(|gamma|)).
It gives absolute convergence of the log partition Ursell series,
and a sum over clusters touching any specified vertex of absolute
cluster weights multiplied by exp(total polymer size) bounded by
S0. This last statement follows by rooting at a polymer containing
that vertex and summing the usual rooted bound
|w(gamma)| exp(2|gamma|). Repeated polymers are counted with their
multiplicities in total size. A cluster's union is connected,
so a cluster reaching graph distance d has size at least d+1;
the weighted estimate supplies the tail S0 exp(-d).
The argument is uniform over all finite subsets and all heat
cutoffs. The KP theorem and Gaussian hypercontractivity are
documented mathematical dependencies, not fully formalized in Lean.

## 4. Local sources, moments and connected correlations

For a bounded measurable local observable F_i with |F_i|<=1,
replace W_i by W_i(1+z F_i). On the complex disk |z|<=b/8
the modified f_i has Lp norm <=eta+4|z|<=b. The same argument
works for a product F_i of d<=8 smooth real smeared field
coordinates supported within cell i, with each test L2 norm<=L.
The reference covariance operator has norm <=1/mu: for the
truncated heat kernels use the L1 norm bound of each convolution
and integrate exp(-mu*t). Each pairing has variance <=L^2/mu.
Gaussian moment bounds and Holder give
||F_i||_(2p)<=H=[max(1,2p max(1,d) max(1,L/mu,L))]^d.
Take source radius z0=b/(8H) (H=1 for bounded tests).
With Holder ||W_i F_i||_p<=4H, the same activity bound holds.
Polynomial sources are linear factors, not potentially
nonintegrable exponential sources.

For a source at cell i, the derivative at zero of the analytic
log partition equals the normalized expectation. For two distinct
cells with independent source variables, the mixed derivative
equals their connected covariance. Only clusters containing the
marked cells contribute. Cauchy's estimates and the anchored
weighted sum bound imply the volume-independent moment bound
S0/z0 and the two-point bound S0 exp(-d)/z0^2 for equal source
budgets at graph distance d>=1. Two finite systems whose couplings
and cell inclusion agree within graph distance d-1 of i have
expectations differing by at most 2 S0 exp(-d)/z0 (the two tails).
This compares arbitrary deletions or changes of weak couplings
outside the neighborhood on the same reference law; it does not
compare arbitrary conditioned exterior field configurations.
The code uses the rational upper bound 2^-d, and for bounded tests
caps errors at two. Half the supremum over tests |F|<=1 is TV.
In cell max-norm index distance, graph distance is at least the
index distance divided by J, so the analytic exponential rate is
at least 1/J in that norm. No transfer reconstruction follows:
the truncated reference has not been shown reflection positive.

## 5. Thermodynamic existence and finite-window consistency

For any finite number of marked cells, independent small complex
sources give the same uniform cluster bound on their polydisc.
Derivatives of the log series converge by dominated convergence
under exhaustion. Mixed derivatives give cumulants; the finite
moment-cumulant identity gives convergence of joint moments for
these bounded tests or fixed single-cell smeared polynomials.
This is not just pairwise decorrelation.

For arbitrary bounded observables supported in a finite collection
of white-noise blocks, a direct insertion argument also gives
local marginal TV convergence. Let H be the finite set of cells
whose noise neighborhoods meet those of the observable F, |F|<=1.
In expanding the numerator E[F product W_i], group the activated
components touching H into U (possibly empty). Every component
of U is connected and touches H. All remaining components are
independent of F and of U. The exact numerator is the sum of

    E[F product_(i in U) f_i] Z_(Lambda excluding H union N[U]),

where N[U] is the closed graph neighborhood of U and H is
intersected with Lambda in finite volume. Divide by Z_Lambda.
The log partition ratio is a sum of clusters touching the deletion
set, so its absolute logarithm is at most S0(|H|+(D+1)|U|).
The coefficient is bounded by b^|U| by coloring and |F|<=1.
Since (D+1) S0<=1, the absolute sum is bounded by
exp(S0 |H|) times the sum of products of polymer weights
b^|gamma| exp(|gamma|) over compatible collections meeting H.
That sum is at most exp(S0 |H|), by dropping compatibility and
using the anchored bound. The same reasoning with exp(2|U|)
gives a uniform exponentially summable tail in |U|.
For each fixed U, partition ratios converge since their log
cluster sums are absolutely summable and the deletion set is
finite. Dominated convergence is uniform in |F|<=1, because the
coefficient bound does not depend on F. Thus the finite-window
marginals are Cauchy in TV. Their limits are consistent; apply
the classical projective extension theorem to countably many
spatial unit blocks of white-noise coordinates (each a standard
Borel countable Gaussian coordinate space). This defines a
thermodynamic probability law on the noise coordinates. Local
truncated fields and Wick integrals are measurable functions
of finitely many noise blocks; the local TV limits are absolutely
continuous relative to those blocks' reference laws, so the
reference almost-sure definitions remain valid. The construction
establishes the weak-coupling free-exhaustion limit for the
fixed-range model, invariant under cell translations for identical
translated tests. It does not assert uniqueness among all
arbitrary exterior-conditioned Gibbs specifications.

## 6. Pressure and ultraviolet stability

For identical translated interactions assign each log cluster
coefficient equally to its distinct occupied vertices. The
infinite anchored sum at a vertex exists and is translation
invariant, with absolute value <=S0. The difference between
finite square pressure and this limit is the missing cluster
weight averaged over vertices. At max-norm index distance j
from the exterior the omitted weight is at most
S0 exp(-ceil(j/J)). At most 4L sites occur in each layer of
an L by L square, so summing the geometric series gives the
conservative error <=8 J S0/L (also <=2 S0).
This is a pressure per unit cell, with no numerical calculation
of continuum polymer activities asserted.

At heat cutoff e=2^(-8k), the local cutoff L2 error is <=C 2^-k.
Hypercontractivity and Holder imply
||W_i(e)-W_i||_p<=8 lambda (2p-1)^2 C 2^-k.
Coloring and telescoping the full products bound the finite
volume unnormalized L1 difference by n times this error times
(1+eta)^(n-1), where n=|Lambda|. Normalization and Jensen give
the same bound on TV, capped at one. The volume factor is
returned symbolically. This finite-volume estimate alone is
not uniform in n. Local joint removal of UV cutoff and volume
exhaustion instead follows from the uniformly weighted cluster
series: for every fixed finite polymer its activities converge
by coloring and the local Lp error, and every fixed collection
of marked sources for cutoff-independent bounded local noise
observables obeys the same bound. For smeared polynomial sources,
the local Gaussian pairings converge in all finite Lp and
Holder gives convergence of the corresponding marked activities.
Uniform summability allows dominated convergence along any
joint sequence of cutoffs and exhausting volumes. For general
bounded local noise tests use the insertion expansion above;
the finite coefficient differences converge uniformly in
|F|<=1 by telescoping. This concerns the common noise law
and fixed smooth smeared observations, not a total variation
limit of arbitrary cutoff field projections.

## 7. Independent finite combinatorial replay

The replay module uses independent symmetric signs xi_e on
edges of a finite simple graph and site weights
W_i=product_(incident e)(1+r xi_e). For a vertex set T,
E product_(i in T) W_i=(1+r^2)^number_of_internal_edges(T).
Compute activities by exact subset Mobius inversion,
check factorization over connected components, then reconstruct
every subset partition independently by a hard-core polymer
recurrence. Compute formal log coefficients of the activation
polynomial by the identity Z'=Z (log Z)'.
This tests the many-body combinatorics including disconnected
sets and higher connected coefficients, not the continuum
integrals. The finite replay is capped at 12 vertices.

## Verification and outstanding obligations

Three Python modules, nine regression methods and six supporting
Lean identities are integrated with pinned Lean 4.14.0 / Mathlib
strict warnings and sorryAx rejection, and all seven TGA tracks.
Lean covers elementary arithmetic; the KP and measure construction
arguments remain classical dependencies. No canonical claim is
promoted. Removal of the spatial truncation at a fixed positive
coupling, uniform arbitrary exterior boundary estimates, full
Euclidean symmetry, reflection positivity and Hamiltonian
reconstruction, and non-Abelian gauge theory remain open.
No physical scalar or Yang-Mills mass gap is asserted for this model.

Run:
    python -m unittest discover -s tests -p 'test_continuum_polymer_thermodynamics.py' -v
