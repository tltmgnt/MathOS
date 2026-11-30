# Unbounded local quartic polymers and shared-link SU(2) Haar integration

## Nonnegative unbounded potential

For a centered finite Gaussian field X with covariance constructed by
local positive rank-one factors, let Y_i=phi_i+X_i and
V_i=(Y_i^2-3v)^2. The constant 9v^2 relative to the usual Wick
polynomial is harmless for normalized actions. Assume g>=0,
|phi_i|<=B, C_ii<=sigma, maximum covariance dependency degree Delta,
and q=Delta+1. No restriction on the real fluctuation X_i is imposed.
The Mayer factor f_i=exp(-g V_i)-1 satisfies |f_i|<=min(1,g V_i).

A proper q-coloring exists by greedy coloring; within each color the
Gaussian coordinates are jointly independent, including singular
covariance. Hölder across colors, followed by factorization within
colors, bounds E prod_{i in S}|f_i| by prod ||f_i||_q.
The polynomial inequality V_i<=16 X_i^4+16 B^4+18v^2 and
Gaussian moments E|X_i|^(4p)<=(4p)^(2p) sigma^(2p) give
||V_i||_p <= M_p=16(4p)^2 sigma^2+16 B^4+18v^2.

Take e=g M_(2q). For marked sites T subset S with |X_i|>=R, apply
Cauchy-Schwarz inside the L^q norm at each marked site:
||f_i 1_(|X_i|>=R)||_q <= g M_(2q) P(|X_i|>=R)^(1/(2q)).
Gaussian moment Markov gives the last probability factor <=
min(1,sqrt(2q sigma)/R) <= delta=min(1,max(1,2q sigma)/R).
Consequently E prod |f_i| prod_{i in T}1_(|X_i|>=R)
<= e^|S| delta^|T|. This is a marked activity bound, not a
probability estimate under the interacting normalized measure.

Disconnected Gaussian components factorize exactly, so the polymer
representation and local KP theorem from LOCAL_POLYMER_RG.md apply
with epsilon replaced by e. For size weight w>1, D=max(1,Delta),
r=2w e, sufficient conditions are D^2 r<1 and
(Delta+1)r/(1-D^2 r)<=1/2. The weighted rooted cluster tail is
<=1/(2 w^(K+1)) after total size K. The criterion is independent
of volume but depends on bounded degree, variance and background.
Its conservative constants can require very small positive g.

## Finite exact activity interval

For any nonempty subset S, inclusion-exclusion expresses
E prod f_i as the signed sum of E exp(-g sum_{i in T} V_i)
over T subset S. The latter exponential is bounded between adjacent
Taylor partial sums of orders N and N+1 for nonnegative argument
by the integral remainder, even if the infinite series diverges.
All required moments of the polynomial sum are evaluated by exact
rational Gaussian integration by parts:
E Y^p = phi_i E Y^(p-e_i)
 + sum_j (p_j-delta_ij) C_ij E Y^(p-e_i-e_j),
where i has p_i>0 and zero coefficients are omitted.
This handles degenerate Gaussian covariance as well. Clip the
signed enclosure using the known sign (-1)^|S| and local activity
majorant. Explicit computational caps: subset size 5, Taylor order 4.
No claim that raising the perturbation order indefinitely converges.

The engine encloses individual actual activities and supplies a
uniform KP tail criterion; it does not yet replay the complete rooted
quartic cluster sum or extract running couplings from it. Backgrounds
are bounded real values, not complex analytic small-field domains.

## Exact shared-link Haar integration

Use the rational unit quaternion representation of SU(2). Let A_j
be fixed staples with the same endpoint gauge covariance as U.
The local weight is exp(sum_j beta_j Re(U A_j^-1)).
Under normalized Haar measure, U is uniform on S^3. Put
h=sum_j beta_j A_j and z=||h||^2. Rotational invariance and the
S^3 even moments E U_0^(2n)=(2n)!/(4^n n!(n+1)!) imply
I(z)=integral exp(h dot U) dU=sum_{n>=0} z^n/(4^n n!(n+1)!).
The omitted series is bounded by a geometric tail from its first
omitted term and the next ratio. All arithmetic is rational, including
log enclosures via the existing Grid logarithm implementation.
Common left/right SU(2) multiplication preserves the source norm,
so the integrated weight is gauge invariant.

For f(z)=log I(z), comparison with 1+z/8 and exp(z/8) (using
(n+1)!>=2^n) gives z/8-z^2/128<=f(z)<=z/8.
For two staples A,B with coefficients beta,gamma the connected log
weight f(z)-f(beta^2)-f(gamma^2) has leading term
beta gamma Re(A B^-1)/4 and remainder between
-z^2/128 and (beta^4+gamma^4)/128. The implementation supports
any finite list of staples, subtracting the individual log weights.
This is actual one-link Haar marginalization with generated
gauge-invariant interactions; arbitrary repeated blocking is not
closed in the input linear staple family.

## Verification scope

Python: python -m unittest discover -s tests -p 'test_unbounded_polymer_haar.py' -v
Lean: formal/UnboundedPolymerHaar.lean (six supporting inequalities).
Classical Gaussian integration by parts, Hölder, KP and normalized
Haar sphere moments are documented dependencies, not end-to-end Lean
proofs. No spatial rescaling, uniform ultraviolet covariance
decomposition, contractive irrelevant flow, continuum trajectory,
field-theory Borel summability or physical mass gap is established.
