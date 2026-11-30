# Multiscale effective actions and running scalar mass

This scoped milestone extends QUARTIC_BOREL_DENSE.md without promoting a
canonical Millennium claim. Two exact transformations are distinguished.

## Finite dense quartic blocks

Let U(x)=x^T J x/2+sum_i g_i(x_i^4-6v_i x_i^2), g_i>=0.
A constant shift in the Wick polynomial is irrelevant. If
L=J-diag(12g_i v_i) has positive Gershgorin margin a, then Hess U>=L>=a I.
For any retained coordinates x and eliminated y, let S be the Schur
complement of L_yy in L. Completing the square gives
U(x,y)-x^T S x/2 jointly convex. Prékopa's theorem implies the exact
negative log marginal minus x^T S x/2 is convex. This also applies
successively to the full nonpolynomial action. Since
x^T S x=min_y (x,y)^T L(x,y)>=a||x||^2, the same floor holds at every
stage. Fubini and Schur associativity imply order-independent final
marginals and lower matrices for a fixed retained set.

For a retained coordinate i, differentiation of the original marginal
gives Hess_ii F(x)=J_ii+12g_i x_i^2-12g_i v_i minus the conditional
variance of the partial derivative of U. In particular the diagonal
upper bound at zero is J_ii-12g_i v_i. The entire action is even
under simultaneous sign reversal. Strong log-concavity and the
Brascamp-Lieb bound on tilted variances yield centered sub-Gaussian
coordinate tails <=2 exp(-a R^2/2). For a normalized scalar marginal
F(x)-F(0)>=a x^2/2. Bounds are dimension independent if the input
Gershgorin margin is uniform. This is finite decimation, not a spatial
rescaling or infinite-volume construction.

## Gaussian covariance shells

For scalar U=m x^2/2+g x^4 with m>0 and g>=0 define
P_t f(x)=E f(x+N(0,t)); F_t(x)=-log(P_t exp(-U)(x)/P_t exp(-U)(0)).
The exact normalized action transformations compose by t+s. No polynomial
truncation is fed back into the flow. The joint curvature argument with
U(y)+(y-x)^2/(2t) gives F_t''>=m/(1+mt). At t=0 use the input
polynomial exactly; for g=0 the whole Gaussian flow is exact.

For t>0, let k=m+1/t and let Y have density proportional to
exp(-k y^2/2-g y^4). F_t(x)=x^2/(2t)-log E exp(xY/t).
At zero the running mass is 1/t-EY^2/t^2, and the running quartic
coefficient is -(EY^4-3(EY^2)^2)/(24t^4). Rational Darboux sums use
monotonicity of y^p and the exponential weight separately, with
Gaussian tail bounds from integration by parts:
I_0<=exp(-k R^2/2)/(kR),
I_p<=R^(p-1)exp(-k R^2/2)/k+(p-1)I_(p-2)/k.
The common half-line normalization cancels in moment ratios. Unresolved
positive denominators are rejected rather than silently approximated.

Every real exponential tilt has curvature k. Brascamp-Lieb applied to
its log MGF gives centered sub-Gaussian variance proxy 1/k and
E|Y-EY|^(2j)<=2*j!*(2/k)^j. With mu_p centered moments, the sixth
cumulant satisfies |kappa_6|<=mu_6+15mu_4 mu_2+10mu_3^2+30mu_2^3
<=526/k^3, using Cauchy-Schwarz, mu_2<=1/k, mu_4<=16/k^2,
mu_6<=96/k^3. Taylor's theorem and evenness therefore give the global
weighted remainder bound
|F_t(x)-F_t''(0)x^2/2-F_t''''(0)x^4/24|
<=526 |x|^6/(720 k^3 t^6).
This bound is valid for t>0, but not uniformly bounded as t approaches
zero; the zero-shell case is handled exactly. The curvature floor
is uniform along any trajectory with bounded total variance.
The norm controls Taylor error against the exact coefficients, not
the numerical midpoint of their enclosures.

Engineering scaling d-p(d-2)/2 classifies derivative-free scalar
monomials at the Gaussian fixed point only. For a Wick mass target a,
the supplied cutoffs require bare mass >=a+12g v at each cutoff to
maintain the zero-mode convexity criterion. No cutoff limit is inferred.

## Verification and open obligations

Python: python -m unittest discover -s tests -p 'test_multiscale_effective_actions.py' -v
Lean: formal/MultiscaleEffectiveActions.lean (algebraic contracts only).
Analytic dependencies: Prékopa, Brascamp-Lieb, differentiation under
integral, Gaussian convolution/Fubini, Taylor and integration by parts.
The Python replay checks the exact arithmetic certificate, not those
analytic theorems. Pinned CI is required for Lean proof verification.

No spatial covariance-shell integration, interacting RG fixed point,
scale-uniform polymer remainder, nonperturbative continuum trajectory,
or field-theory Borel summability is proved here. Non-Abelian transfer
would additionally require gauge-equivariant blocking, gauge-orbit and
zero-mode treatment, compact-group integration, generated Wilson-loop
interactions and gauge-invariant multiscale estimates. Scalar positive
curvature does not provide a physical Yang-Mills spectral mass gap.
