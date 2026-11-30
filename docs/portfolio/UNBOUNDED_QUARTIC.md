# Unbounded sparse smeared Wick quartics: stability and localization

## Scope and audit

This branch extends PR #494 at 781d2daa1027cbab6c300c24495dca6fe6a70903.
At initial audit nine workflows had passed, including its nine
Python regressions within the still-running pinned run 46330335908.
The final Lean replay and TOPO workflow were pending.

The new model is unbounded, but it is not the local unsmeared
Phi4_2 action. It tilts the joint law of fixed unit-square
averages of the massive continuum Gaussian on a sufficiently
sparse regular array. The smearing and spacing remain fixed.
The radius of auxiliary heat-kernel localization can go to
infinity at fixed positive coupling. This advances the previous
bounded smeared cosine benchmark by a different proof technique,
not by claiming a convergent quartic perturbation series.

## 1. Uniform covariance and precision estimates

Let mu>0 be the squared mass in [1/16,64]. Use the plane heat
white-noise representation in the previous milestone. Let X_i
be the unit-square average centered at L*i, i in Z^2, L a
positive integer. In a finite set of sites let C be the actual
Gaussian marginal covariance. The same estimates hold for
spatial kernel radius R>=1 and heat-time cutoff epsilon<=1/256
(with no upper heat-time cutoff). All entries are nonnegative.
The common diagonal v obeys

    v0=1/8192 <= v <= 1/mu.

For the lower bound integrate heat times t in [1/256,1/128].
For each point of the concentric square of side 1/2 the
convolution of the square indicator with the radius-truncated
p_(t/2) is at least P(|Z|<=1/4), where E|Z|^2=2t.
Markov gives at least 1-32t>=3/4, hence at least 1/2.
The radius truncation does not affect this ball. Squaring
the convolution, integrating over area 1/4 and using
exp(-mu*t)>=1/2 gives the claimed lower bound.
The upper bound follows from the L2 contraction of each
convolution and integration of exp(-mu*t).

The previous weighted supremum estimate gives
|C_ij|<=B exp(-alpha L|i-j|_1), B=16/mu,
alpha=min(1,mu)/4. Set a=alpha/2 and choose integer k>=1
such that

    B*4*2^(-k)/(1-2^(-k))^2 <= v0/8.

For L>=ceil(k/a) the off-diagonal row sum weighted by
exp(a L|i-j|_1) is <=v/8, since each lattice shell has 4n
sites. The code evaluates this explicit spacing and bound.
For any finite subset the same weighted row bound holds.
The weighted absolute row norm is submultiplicative by the
triangle inequality for distance. The Neumann series for
C=v I+E gives J=C^-1 and

    ||v J-I||_a <= (1/8)/(1-1/8)=1/7.

In particular J_ii>=6/(7v) and the weighted off-diagonal
row sum of J is <=1/(7v). The spectrum of C is between
7v/8 and 9v/8 by the symmetric row bound, hence J>=8/(9v) I.
These bounds are independent of volume and localization.

## 2. Actual unbounded quartic Gibbs law

For couplings 0<=lambda_i<=lambda tilt the finite Gaussian
marginal by product exp(-lambda_i H4(X_i,v)), where

    H4(x,v)=x^4-6v*x^2+3v^2=(x^2-3v)^2-6v^2.

This is the Wick quartic of the *smeared* Gaussian variable
using its own finite variance. It is not the integral of
the point-field Wick polynomial. Each partition is >=1 by
Jensen and the zero reference mean, and is <=exp(6 sum_i
lambda_i v^2) by the displayed pointwise lower bound.

The Lebesgue negative log density has Hessian
J+diag(12 lambda_i x_i^2-12 lambda_i v).
At lambda<=mu^2/48 we have 12 lambda v^2<=1/4, so its
Hessian is >=1/(2v) I >= mu/2 I. Every single-coordinate
conditional potential also has second derivative >=1/(2v).
The diagonal J bound alone gives 6/7-1/4>1/2.
Classical Brascamp-Lieb (also applied to linear exponential
tilts) gives centered sub-Gaussian coordinate moment generating
functions <=exp(t^2/mu) since the law is globally sign symmetric.
In particular E X_i^2<=2/mu, E|X_i|<=M=max(1,2/mu), and

    P(|X_i|>=r) <= 2 exp(-mu*r^2/4).

Integrating this tail for integer d>=2 gives
E|X_i|^(2d)<=2 d! (4/mu)^d <= (2d)! (2/mu)^d;
the variance bound also implies the displayed conservative
bound for d=1. All are independent of the number of sites.
The code reports these bounds and the log partition per site
interval [0,6 lambda/mu^2]. These are nonperturbative real
positive-coupling estimates.

## 3. Weighted conditional comparison and thermodynamic array

For a strongly convex one-dimensional conditional potential
U with U''>=m0, changing its linear field by h changes the
conditional law in W1 by at most |h|/m0. More generally
the W1 comparison for two such potentials U,V is bounded by
E_V|U'-V'|/m0; this follows by synchronous overdamped Langevin
coupling, using the one-dimensional monotonicity inequality,
or the corresponding Stein comparison. All potentials here
have finite moments and confining quadratic or quartic growth.
This standard comparison is an analytic dependency.

For fixed reference J and equal site coupling the conditional
influence coefficients are |J_ij|/(1/(2v)). Their weighted row
sum is <=2/7. To compare two finite sets, embed their laws
into the common Gaussian marginal on their union, setting
coupling zero at sites absent from a given tilt. This is exact
by Gaussian marginalization. Use an invariant coupling of the
two random-scan conditional Gibbs samplers, with optimal W1
conditional coupling at each update. Such a coupling exists:
start from the product of the two stationary marginals,
average iterates, use tightness of these marginals and the
Feller property of the continuous conditional quantile maps.
The first moments of differences converge under weak coupling
limits by the uniform second moment bounds. At matched sites
the expected coordinate discrepancies satisfy delta_i <= sum_j
A_ij delta_j. At differing sites use delta_i<=2M from the
marginals. Thus delta <= A delta + 2M*1_(changed sites), with
nonnegative A and weighted norm <=2/7. Inverting by the
Neumann series gives

    delta_i <= (2M)/(1-2/7) exp(-a*d) <=4M exp(-a*d)

if the changed sites have physical l1 distance at least d.
The trivial bound 2M also applies. The same coupling bounds
joint W1 for a fixed finite family by the sum of coordinate
bounds. Hence finite-array free exhaustions converge in joint
W1 and their limits are consistent. Countable projective
extension supplies a probability law on the entire sparse array.
Uniform moments of arbitrary fixed degree imply convergence of
fixed polynomial coordinate moments by truncation and uniform
integrability. This is not a proof of distribution-space
tightness or reconstruction of a homogeneous local continuum
field measure. No arbitrary conditioned exterior values are
compared.

For an additional linear field h X_j, convexity and the influence
matrix are unchanged. Conditional comparison at j has an
additional |h|/m0 discrepancy; the same weighted Neumann bound
gives |E_h F(X_i)-E_0 F(X_i)| <= (4/mu)|h| exp(-a*d) for any
1-Lipschitz coordinate observable. For finite arrays derivative
at h=0 equals Cov(F(X_i),X_j); dominated differentiation holds
by the exponential moment bounds. The covariance bound passes
to the exhaustion limit by moment convergence. It concerns
a linear insertion, not general all-observable clustering or
a physical spectral gap.

## 4. Uniform radius and heat cutoff removal

Compare two Gaussian covariances C,C' with common finite site
set, both satisfying the previous bounds, and let their ordinary
absolute row difference be <=delta. By the inverse identity,

    ||J-J'||_infty <=4 delta/v0^2,

using the Neumann precision norm <=2/v0. The difference of
single-coordinate potential derivatives (evaluated at x with
exterior y) is
    (J_ii-J'_ii)x + sum_(j!=i)(J_ij-J'_ij)y_j
        -12 lambda_i (v-v')x.
Average the conditional W1 comparison over the second stationary
law. Its coordinate first absolute moments are bounded by M.
The conditional discrepancy is at most
(2M/mu)(4 delta/v0^2+12 lambda delta), since |v-v'|<=delta.
Combining this forcing with the influence row sum <=2/7
and bounding the resolvent by 2 gives a uniform coordinate W1
error, capped by 2M. All comparisons are between finite
positive Gibbs measures with their actual variance counterterms.

For spatial removal the previous unweighted smeared covariance
sup difference is <=4/mu exp(-rho R), rho=min(1,mu)/2.
It is also bounded by B exp(-alpha d) at spatial distance d,
because truncation is pointwise dominated by the full covariance.
Taking the geometric mean of these upper bounds and summing over
the sparse array gives the row bound

    delta <= 72/mu exp(-rho R/2),

using 1+4 sum_(n>=1)n 2^(-kn)<=9. This is independent of
volume. For ultraviolet removal, the smeared covariance sup
difference is <=epsilon by L2 convolution contraction (also
for spatially truncated kernels), and the same weighted bound
applies. With epsilon=2^(-2k), k>=4, the row error is <=
9 max(1,B) 2^(-k). Thus both cutoffs can be removed at fixed
positive lambda and fixed spacing, uniformly over finite
arrays. The local joint limit follows by triangle inequality
with the exhaustion estimates. Rational interval exponentials
are used, so bounds at fixed precision may eventually reach
a rounding floor; the analytic bounds and increasing precision
give convergence. The sparse array is a continuum-smearing
benchmark, not an unsmeared Phi4_2 continuum construction.

## 5. Connected Wick diagrams and obstruction to naive Taylor series

For n unit-variance jointly Gaussian variables with common
off-diagonal correlation r in [0,1], consider the Wick
polynomial H_d at each vertex, d<=4. Wick's generating
function permits no self-contractions at a vertex. Each
multigraph of pairings with multiplicities m_ij has degree
d at every vertex, and pairing multiplicity

    (d!)^n / product_(i<j) m_ij!.

Its weight is r^(nd/2). The ordinary moment sums all diagrams;
the joint cumulant sums precisely connected diagrams, by
the moment-cumulant partition identity. The engine enumerates
all multiplicity arrays for n<=5, independently checks
connectivity by graph reachability, and reports both sums.
For example the connected quartic two-point weight is 24 r^4
and the three-point weight is 1728 r^6. This is exact
finite diagram arithmetic, not a convergence theorem for a
renormalized tree expansion of the local quartic action.

Indeed even one Gaussian variable exhibits a fundamental
perturbative obstruction. Set V=(X^2-3v)^2, X~N(0,v), v>0.
At positive lambda the partition E exp(-lambda V) exists
and its right derivatives at zero give the alternating
formal Taylor coefficients E V^n/n!. For X^2>=6v we have
V>=X^4/4. For n>=5, (4n-1)!! >=2*6^(2n)
(check n=5 and the successive ratio), so removing the
region X^2<6v costs at most half the Gaussian 4n moment.
Consequently the absolute formal coefficients satisfy

    E V^n/n! >= (4n-1)!! v^(2n)/(2*4^n*n!).

Successive ratios of the lower sequence are
v^2(4n+1)(4n+3)/(4(n+1)), which tend to infinity.
The formal Taylor series has radius zero at every v>0.
The code evaluates actual moments by exact binomial expansion
and independently verifies the lower sequence. The constant
Wick shift does not change the analytic obstruction (multiplication
by an entire nonzero exponential preserves analyticity at zero).
This explains why the preceding bounded cosine tree-series
argument cannot simply be reused for quartic perturbations.
It does not rule out resummation or a nonperturbative local
quartic construction.

## Assurance

Three Python engines, nine regression methods, six supporting
Lean contracts and seven-track TGA fingerprints are included.
Pinned Lean uses strict warnings and sorryAx rejection. Lean
verifies elementary quartic and comparison inequalities,
not Brascamp-Lieb, stochastic comparison, or the projective
construction. All canonical obligations remain unchanged.
Open: local unsmeared Wick-quartic uniform stability at fixed
positive interaction, removal of the sparse spacing, full
continuum distribution measure and reflection reconstruction,
non-Abelian gauge renormalization, and physical mass gaps.

Run:
    python -m unittest discover -s tests -p 'test_unbounded_quartic.py' -v
