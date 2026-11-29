# Localized interacting continuum fields and two-block cluster estimates

## Scope and prerequisite audit

PR #481 passed all eleven workflows. PR #483 passed its nine Python
regressions but its strict Lean replay failed on the unnecessarySeqFocus
linter at normalization_difference (run 46312732474). Commit
20555def374700e261122adfec48b75c34206bfe replaces the unnecessary
sequence-focus combinator with two tactics. This branch descends from
that repair; its CI must be checked independently.

This milestone constructs localized scalar Wick perturbations on the
massive Gaussian reference on the entire Euclidean plane. The support
area is bounded, but its position and separation from other bounded
blocks are unrestricted. It is NOT the homogeneous interacting
infinite-volume Phi4_2 measure. Uniform integrability below is local
under the Gaussian reference, not a uniform interacting boundary
estimate for a growing sea of interactions.

## 1. Plane covariance and common Gaussian coupling

Use ordinary Lebesgue measure on R^2 and squared mass mu>0. Let
p_t(x)=(4*pi*t)^(-1) exp(-|x|^2/(4t)), the heat kernel. The massive
covariance is C=integral_0^infinity exp(-mu*t) p_t dt. Gaussian white
noise on R^2 times positive heat time realizes the regularized field

    phi_e(x) = integral_(t>=e) exp(-mu*t/2) p_(t/2)(x-y) W(dy,dt).

The cross covariance of two nested heat-time cutoffs is the covariance
at the larger cutoff, by independence of disjoint white-noise times
and heat convolution. In distribution pairing the limit exists in
mean square by the bounded positive resolvent on L2(R^2). The point
variance v_e=integral_e^infinity exp(-mu*t)/(4*pi*t) dt diverges as
e tends to zero. All Wick polynomials use their own actual variance.

For 1<=d<=4, scaling of the heat kernel gives
||p_t||_d <= t^(-(1-1/d)). Minkowski and splitting at time one give

    ||C||_d <= A=4+1/mu,
    ||C-C_e||_d <= 4 e^(1/4), 0<e<=1.

The same bounds hold when the kernel p_(t/2) in the white noise
representation is multiplied by 1_(|x-y|<=R), since its covariance
convolution is nonnegative and pointwise no larger than p_t.
These are degree-specific L^d bounds on the noncompact plane;
an L4 bound alone would not control lower Lp norms there.

## 2. Local Wick polynomials and quantitative cutoff removal

For a real bounded test f with |f|<=1 and bounded support area at
most S (S>=1), let V_e^d(f)=integral f H_d(phi_e,v_e), d=1..4.
The Wick generating-function formula gives covariance d! times
the d-th power of the field covariance. In comparing two nested
heat cutoffs, their cross covariance is the smaller covariance.
The difference of powers and Holder in L^d yield

    ||V_e^d(f)-V^d(f)||_2^2 <= D e^(1/4),
    D=4 S d! d A^(d-1).

Indeed, integrate the absolute covariance-power difference over
the two supports, first bounding the inner integral by its whole
plane integral and then using the area budget S. The same bound
holds for two finite cutoffs at most e. Taking e=2^(-8k) yields
D*4^(-k) for the squared norm and C*2^(-k) for the norm, where
C=max(1,D). The integrated limit belongs to the closed d-th
Gaussian chaos. These estimates are translation independent and
uniform for spatially truncated kernels. The finite code evaluates
the rational constants, not a simulated field or a full numerical
integration of an interacting Schwinger function.

## 3. Uniform local exponential integrability

For nonnegative f<=1, the quartic interaction satisfies
H4(x,v)>=-6v^2. At heat cutoff e_k=2^(-8k) the variance is at most
8k+1/mu (use log 2<=1 and 4*pi>=1). The same bound holds for any
larger heat cutoff and for spatial kernel truncation. Put

    U_k=12 S (8k+1/mu)^2.

The corresponding integrated quartic is bounded below by -U_k/2.
For smaller cutoff compare to e_k in the same family. A negative
tail event V<-U_k implies a fourth-chaos difference of magnitude
at least U_k/2. By classical Gaussian hypercontractivity,
||Y||_p <= (p-1)^2 ||Y||_2 for fourth chaos and p>=2. At p=2k^3,

    P(V<-U_k) <= [8 C k^6 2^(-k)/U_k]^(2k^3).

The majorant 8 C k^6 2^(-k) is decreasing for k>=16.
Search by doubling until this is <=1/2. For any exponent l>=0
increase the resulting threshold K so that
K>=24 S l (16+1/mu)^2. For k>=K this guarantees
l U_(k+1)<=k^3/2. The tail sum gives

    E exp(l max(0,-V)) <= exp(l U_K)+1,

using sum_(k>=K) 2^(-k^3)<=1. Fatou transfers this to the chaos
limit along a subsequence. The estimate is uniform in heat cutoff,
spatial kernel truncation and location of the bounded support. Its
constants depend strongly on S and do not give a volume-uniform
bound as S grows without limit.

For a fixed nonnegative bounded-support interaction, the weight
exp(-lambda V) therefore defines a genuine probability perturbation
of the plane Gaussian measure. The partition is >=1 by Jensen and
the zero Wick mean. Cauchy-Schwarz and the exponential difference
inequality give L1 convergence of cutoff weights, hence TV convergence
of normalized densities on common white-noise coordinates. This is
a local interacting continuum measure, not just a finite lattice.

## 4. Exponential spatial localization

Multiply the heat convolution kernel in the white-noise representation
by 1_(|x-y|<=R) with R>=1. Call the field phi_R and Wick interaction V_R,
with Wick variance adjusted to this truncated field. For each fixed
heat time, the L1 mass omitted from p_(t/2) is exp(-R^2/(2t)).
Young's convolution inequality bounds the difference between the full
covariance and either the cross or truncated covariance in L^d by

    2 integral_0^infinity exp(-mu*t) t^(-(1-1/d))
        exp(-R^2/(2t)) dt.

For t<=R use exp(-R/2); for t>R use exp(-mu*R/2) and retain
exp(-mu*t/2). Thus, with rho=min(1,mu)/2, the difference norm is
at most B exp(-rho R), B=4(4+2/mu). Both covariance norms remain
bounded by A. By the Wick identity and the same integrated Holder
argument, the L2 difference of degree d local interactions is at
most C_R exp(-rho R/2), where

    C_R=max(1,2 S d! d A^(d-1) B).

This applies first at finite heat cutoff and then to the common
chaos limits. The omitted field at a point has finite variance
bounded by integral exp(-mu*t)t^-1 exp(-R^2/t) dt. Use
exp(-R^2/(2t))<=2t/R^2, then split at t=R as above. This gives
variance <= (6/mu) exp(-rho R). For any real smeared test with
L1 norm <=1 (and, for the full distribution, smooth compact
support), Minkowski therefore bounds the field difference L2
by F exp(-rho R/2), F=max(1,6/mu).

The localized fields on two sets at distance strictly greater than
2R depend on disjoint white-noise spatial neighborhoods and are
independent. This statement holds for the distribution pairings
and their renormalized integrated Wick limits, not merely point
samples. The truncation is an auxiliary coupling, not a proposed
reflection-positive regularization.

## 5. Two separated interacting blocks

Let A and B be bounded supports, each of area <=S<=32, with
nonnegative weights f_A,f_B<=1 and common lambda in [0,8].
When the sets are disjoint the combined local interaction obeys
the area budget 2S. Compare the joint tilt with the same tilt
using truncated kernels. Apply the uniform Nelson estimate at
2lambda to the combined support, and write E=lambda U_K.
The two weight L2 norms are <=2 exp(E). Thus the unnormalized
weight L1 difference is <=4 lambda C_R exp(E-r R),
r=rho/2, where C_R is the area-2S quartic constant (despite its
notation it is independent of R). Normalization with partitions
>=1 bounds TV of the two densities by this L1 difference.

Take bounded observables of absolute value <=1 which are
1-Lipschitz functions of real smeared fields supported in the
individual blocks, with smooth tests of L1 norm <=1.
The common-coupling field estimate and Cauchy-Schwarz, including
the two-factor telescoping difference for products, bound the
expectation change by

    P exp(E-r R), P=8 lambda C_R+4 F.

The same upper bound applies to either separately tilted block
using the combined area constants. For distance>2R, the
localized joint tilt factorizes into its two independent tilted
blocks. Hence the connected covariance in the actual joint
two-block measure, and the difference of its product expectation
from the product of the two separately tilted expectations, are
each bounded by 3 P exp(E-r R). Likewise log Z_joint differs
from log Z_A+log Z_B by at most
12 lambda C_R exp(E-r R), because all partitions are >=1
and the truncated partition factorizes. The engine chooses a
conservative sufficient R using exp(-s)<=1/(1+s), and returns a
strict separation requirement. These bounds decay exponentially
with separation at fixed local support and coupling, but do not
control arbitrary chains of intervening interacting blocks,
a fixed-density polymer expansion, or a uniform physical gap.
The numerical separation modulus can be extremely large.

## 6. Conditional spectral diagnostics

Suppose a reconstructed positive Hamiltonian H has a vacuum,
and a dense centered family of vectors satisfies
<psi,exp(-tH)psi> <= C_psi exp(-d t) for all sufficiently large t,
with common d>0. Positivity of the spectral measures then
excludes spectral support below d on the vacuum complement.
This uses the spectral theorem, not a finite sampled fit.

Separately, for a centered vector with nonnegative spectral
measure nu, suppose nu([0,infinity))<=M and C(t)>=L at t>0.
Then for an energy budget B>0,

    C(t)<=nu([0,B])+M exp(-Bt),
    nu([0,B])>=max(0,L-M exp(-Bt)).

The engine encloses the exponential and returns a rigorous
lower bound conditional on the supplied correlation bounds.
A positive lower bound with B<d is incompatible with the
proposed dense-family gap hypothesis. This is a useful independent
finite-energy visibility test, not a derivation of either input
correlation estimate or a physical gap. No reconstructed interacting
homogeneous Hamiltonian is provided by the two-block argument.

## Assurance

Nine regression methods and six supporting Lean identities are
added to pinned strict Mathlib replay. Classical heat-kernel,
Wick, Gaussian hypercontractivity, probability and spectral
theorems are analytic dependencies. The Lean contracts verify
supporting algebra only. All seven TGA tracks retain zero
canonical promotions. The outstanding steps include growing
interacting supports, fixed-density cluster summability,
boundary independence, homogeneous infinite-volume Schwinger
functions, relativistic OS reconstruction and non-Abelian
physical mass gap. No Millennium Prize proof is claimed.

Run:
    python -m unittest discover -s tests -p 'test_localized_continuum_clusters.py' -v
