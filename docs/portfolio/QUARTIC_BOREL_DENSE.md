# Nonperturbative quartic resummation, dense-field stability and block flow

## Scope and audit

This milestone extends PR #497 at 19f27d3468df28a664fe789e6070a58b5b80094c.
At initial audit its nine Python regressions passed in pinned run
46331170054; final Lean replay was pending. The three benchmarks below
are deliberately separate: one Gaussian variable, a dense fixed-unit
lattice, and a two-site effective action. None proves the interacting
local continuum Phi4_2 limit or non-Abelian renormalization.

## 1. Actual scalar Borel-Laplace resummation

Let X be a centered Gaussian of variance v>0, V=(X^2-3v)^2,
and Z(g)=E exp(-g V) for g>=0. This is the shifted Wick-quartic
partition, differing from the unshifted partition by exp(-6g v^2).
The exact moments are evaluated by binomial expansion and Gaussian
even moments E X^(2k)=(2k-1)!! v^k. The previous milestone proved
that the formal ordinary Taylor series has zero radius.

Nevertheless, using (a+b)^(2n)<=2^(2n-1)(a^(2n)+b^(2n)),
(4n-1)!!<=16^n(n!)^2 (induction by the successive ratio),
and 9^n<=16^n, we have
    E V^n <= (64 v^2)^n (n!)^2.
Hence the coefficients of the partition expansion obey a Gevrey-1
bound (64 v^2)^n n!. For real g>=0 the Taylor remainder of exp(-gV)
after n terms is bounded by (gV)^n/n!; taking expectation gives the
actual positive-axis asymptotic remainder g^n E V^n/n!.

The Borel transform B(s) has the convergent series near zero
    B(s)=sum_(n>=0) (-s)^n E V^n/(n!)^2,
with radius at least 1/(64 v^2). It continues along the positive
axis by the angular Bessel representation
    B(s)=E J0(2 sqrt(s V)),
    J0(2 sqrt(z))=(1/(2*pi)) integral_0^(2*pi)
                  cos(2 sqrt(z) cos(theta)) dtheta.
In a complex neighborhood of each positive s the expectation
is analytic: choose the local square root, and bound the absolute
cosine by exp(2 |Im sqrt(s)| |X^2-3v|), integrable whenever
|Im sqrt(s)|<1/(4v). Near zero the series and expectation agree
by absolute integrability from the moment majorant. Thus this is
analytic continuation, not merely a formal evaluation. On s>=0
|B(s)|<=1. For each fixed V, termwise integration of the entire
Bessel series against exp(-t) is legitimate, since the integrated
absolute series is exp(gV), finite for fixed V. It yields
    integral_0^infinity exp(-t) J0(2 sqrt(g t V)) dt=exp(-gV).
The real-axis Bessel bound then permits Fubini with the Gaussian
expectation without requiring E exp(gV)<infinity. Consequently
    Z(g)=integral_0^infinity exp(-t) B(g t) dt.
This proves positive-direction Borel-Laplace summability for the
single-variable shifted partition. It does not establish field
theory Borel summability or the analyticity of the thermodynamic
log partition.

For numerical enclosure, truncate X to [-R,R], use symmetry and
equal cells on [0,R], enclose the Gaussian density by exact
rational interval arithmetic (Machin pi and outward square root).
For the Bessel factor at each midpoint use the alternating power
polynomial with absolute remainder z^n/(n!)^2, from the global
cosine Taylor remainder and the angular even moment. The angular
formula also gives an x-Lipschitz bound 4 sqrt(s) R inside the
box. For the direct partition use interval evaluation of the
shifted square and exponential. The omitted Gaussian probability
is at most 2 exp(-R^2/(2v)), capped at one. Both integrands have
absolute value <=1. These enclosures may be wide at coarse
resolution or insufficient polynomial order. Independently enclose
the Borel-Laplace integral on a finite time interval: its omitted
tail is at most exp(-T), and |B(s)-B(s')|<=E V |s-s'|=6v^2 |s-s'|
by differentiating the angular cosine and using |sin z|<=|z|.
Each time cell uses the exact exponential mass and an enclosure
at its midpoint expanded by the Lipschitz error. Intersect the
result with a separately computed direct partition enclosure.
This is a reproducible numerical consistency check, not the proof
of the identity, which is the analytic Fubini argument above.

## 2. Dense lattice quartic law

On every site of the unit square lattice take a real scalar.
On a finite subset with zero exterior field the free precision
is J=(mu+4*kappa)I-kappa A, where A is internal nearest-neighbor
adjacency, mu,kappa>0. The infinite Gaussian variance v is the
diagonal of the infinite inverse, bounded by 1/mu. Its interval
is computed by the earlier exact killed-walk/Green implementation
with mass mu/kappa, then divided by kappa. Use this same fixed
infinite-reference Wick variance for every finite volume, not
a changing finite-volume normal-ordering prescription.

The Gibbs Lebesgue density is proportional to
    exp(-x^T J x/2 - sum_i lambda H4(x_i,v)),
where H4=x^4-6v x^2+3v^2 and lambda>=0.
If lambda<=mu^2/24, then 12 lambda v<=mu/2 and the Hessian is
bounded below by m I with m=mu/2. The single-site conditional
curvature is at least m+4*kappa, independently of the neighbors.
The full precision is local, so the conditional W1 influence
per internal neighbor is at most kappa/(m+4*kappa); the row
sum q=4*kappa/(m+4*kappa)<1. No sparse spatial placement is
required. The one-dimensional strong convexity W1 comparison
and Brascamp-Lieb exponential tilt argument are the same
classical dependencies documented in the preceding milestone.

Global sign symmetry and uniform strong convexity imply
centered sub-Gaussian coordinate bounds E exp(t X_i)<=exp(t^2/mu),
E X_i^2<=2/mu and P(|X_i|>=R)<=2 exp(-mu R^2/4).
The previous conservative even-moment bounds follow by tail
integration. Let M=max(1,2/mu) bound E |X_i|. Comparing nested
finite zero-exterior volumes, condition the larger law on the
sites outside the smaller volume. Its internal conditionals
have the same precision, variance and quartic coupling, but
nonzero exterior fields. Couple the conditional Gibbs sampler
to that with zero exterior and average over the exterior law.
The expected discrepancy at each interior site satisfies the
nearest-neighbor influence recursion, with exterior expected
discrepancy at most M. For a site at graph distance d>=1 from
the exterior of the smaller set, the stopped nearest-neighbor
walk expansion gives discrepancy <= M q^d: at each step
the influence matrix is q times the simple random-walk
transition, and an exterior hit needs at least d steps.
The possible residual after n steps vanishes by q^n times
the uniform first moment bound. For fixed finite sets the sum
of these coordinate errors controls joint W1, hence consistent
finite-array marginals converge along exhaustion. Projective
extension constructs the free-exhaustion infinite lattice law.
Uniform moments give fixed polynomial moment convergence.
This is not a uniform estimate for arbitrary prescribed
exterior fields, nor a continuum scaling theorem.

Adding a linear source h X_j changes the conditional law
at j by W1 at most |h|/(m+4*kappa). The Neumann expansion of
the influence matrix bounds the response at i by
|h| q^d/[(m+4*kappa)(1-q)]=|h| q^d/m, where d is graph distance.
Differentiating finite-volume expectations and passing to
exhaustion by moment convergence gives
    |Cov(X_i,X_j)|<= (2/mu) q^d.
This is an actual dense fixed-lattice correlation benchmark;
no physical transfer Hamiltonian is reconstructed.

## 3. Counterterm scaling obstruction

For a two-dimensional periodic lattice with physical spacing a,
use L2 coordinates x_i=a phi_i. The local interaction
lambda a^2 H4(phi_i,v_phi) is lambda/a^2 H4(x_i,a^2 v_phi).
At zero field the constant-mode Hessian eigenvalue is
    mu-12 lambda v_phi.
Here mu is the fixed bare squared mass in the free precision,
and v_phi is the point variance of its Gaussian field.
If a certified lower bound on v_phi makes 12 lambda v_phi>=mu,
the global strict convexity strategy cannot apply. The earlier
two-torus variance estimates exhibit logarithmic divergence
under refinement. This module evaluates the conditional
obstruction from a supplied lower bound; it does not determine
a renormalized mass trajectory, disprove continuum existence,
or show that nonconvex constructive methods fail.

## 4. Exact one-site elimination and effective action bounds

Consider precision [[A,-b],[-b,D]], A,D>0, b>=0,
with the same local Wick-quartic term at each of two sites.
Let a0=A-12 lambda v and d0=D-12 lambda v.
Require a0,d0>0 and a0*d0>b^2. Integrating out the second
site exactly yields the first-site effective action relative
to its value at zero:
    U_eff(x)-U_eff(0)
       = A x^2/2 + lambda(x^4-6v x^2)
         - log E exp(b x Y),
where Y has the even one-site tilted law with diagonal D.
The strong convexity d0 of Y gives
    0<=log E exp(b x Y)<=b^2 x^2/(2 d0).
The second derivative of the log moment generating function
is b^2 times the variance under the additional linear tilt,
at most b^2/d0 by Brascamp-Lieb, and nonnegative. Hence
    a0-b^2/d0 <= U_eff''(x) <= A+12 lambda x^2-12 lambda v.
The positive lower bound is a Schur-complement inequality.
The code encloses the exact effective action and curvature,
not a polynomial fit. For nonzero quartic coupling exact
elimination generally produces a nonpolynomial interaction;
the original quartic family is not closed. This is one
coarse-graining step, not a multiscale RG fixed-point theorem.

## Assurance

Three modules, nine regression methods and six supporting Lean
identities are integrated into strict pinned Mathlib replay.
Classical Gaussian integration, analytic continuation, Fubini,
Brascamp-Lieb, strong convexity comparison and projective
extension remain analytic dependencies rather than end-to-end
Lean proofs. All seven TGA tracks retain zero canonical
promotions. Field-theory Borel summability, dense local
continuum renormalization, multiscale effective interaction
control, reflection-positive continuum reconstruction and
the physical Yang-Mills mass gap remain unresolved.

Run:
    python -m unittest discover -s tests -p 'test_quartic_borel_dense.py' -v
