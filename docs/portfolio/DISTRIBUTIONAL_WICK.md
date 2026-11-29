# Distribution-valued massive Gaussian fields and finite-volume Wick Gibbs limits

## Scope and audit
This branch extends PR #473 at ab3a70fcea57ff4e447e51db4fc80b0c2168719d.
PR #471 passed all eleven workflows including pinned replay 46272266172.
The nine Python regressions of #473 passed in 46273037473; at initial
audit its final Lean replay and TOPO verification remained pending.
This is a fixed-volume scalar two-dimensional model, not a gauge field.

## Gaussian reference measure
On the period-2pi two-torus with normalized Haar measure put mu=m^2>0.
The massive Gaussian covariance has Fourier coefficients
a_k=1/(mu+|k|^2), k in Z^2. Use a common set of independent real Gaussian
coordinates in the orthonormal real Fourier basis (constant and sqrt(2)
times sine/cosine for each opposite-frequency pair). This defines all
nested square and spatial-only projections on a common probability space.
For a finite set of Fourier tests the covariance is the weighted Gram;
the omitted Gram is PSD by the same positive weights. Exact rational
matrix checks are provided.

A max-norm shell r>=1 contains 8r frequencies, with r^2<=|k|^2<=2r^2.
The cutoff point variance v_N=sum_(|k|infty<=N) a_k is bounded below
by 1/mu+sum_(r=1..N) 8r/(mu+2r^2), which diverges logarithmically.
The upper bound uses the harmonic sum and dyadic grouping.
The Fourier series is instead Cauchy in mean-square H^-1, with
E||phi||_(H^-1)^2 <= 1/mu+12 and mean-square tail <=4/N^2,
by integral comparison with 8 sum r^-3. In H^-2 the tail is <=2/N^4.
Closed H^-1 balls are compact in H^-2 by finite-dimensional
projection and uniform Fourier tail control; Markov gives the stated
compact-set probability. These are actual Gaussian distribution-valued
limits and do not assert pointwise convergence.

## Wick counterterms and chaos limit
For a cutoff variance v use the Gaussian Wick polynomials
H_1=x, H_2=x^2-v, H_3=x^3-3vx, H_4=x^4-6vx^2+3v^2.
For bounded real test f, V_N^d(f)=integral f H_d(phi_N,v_N).
Their means vanish and the Wick generating-function identity gives
E[H_d(X,v_X)H_e(Y,v_Y)]=1_(d=e) d! Cov(X,Y)^d.
For nested cutoffs the cross covariance is exactly the smaller
covariance. The constant-test finite moments are therefore
d! times the zero Fourier coefficient of C_N^d. The engine evaluates
this coefficient by exact rational convolution and computes the
difference variance and cross covariance. The finite calculation
is capped at N=4, separately from the analytic tail estimate.

For a dyadic level k, max-norm radius N>=2^k, the tail of the
ell^(4/3) sum of a_j is bounded by 24(2/3)^k: shell block
[2^i,2^(i+1)-1] contributes <=8*2^(-2i/3), and
2^(-2/3)<2/3. The full sum is <=A=max(1,mu^-2)+24.
Hausdorff-Young gives ||C||_4<=A and the tail L4 norm
<=24(5/6)^k, since (2/3)^3 <= (5/6)^4.
These bounds apply to any omitted subset outside the square,
in particular the spatial-only cutoff which retains all temporal
frequencies. Factor the difference of d-th powers and apply Holder
on normalized measure to get
    E|V_M^d(f)-V_N^d(f)|^2 <= ||f||_infty^2 D (5/6)^k,
    D=d! d A^(d-1) 24.
This applies to nested cutoffs and comparison with the full L4
covariance. Both cutoff families have a common L2 limit, by comparing
each to the contained square cutoff. The L2 norm bound is
||f||_infty C (11/12)^k with C=max(1,D). The limit belongs to the
closed d-th Gaussian chaos; classical Gaussian hypercontractivity
gives ||Y||_p<=(p-1)^(d/2)||Y||_2 for p>=2.
The classical Gaussian, Fourier and hypercontractivity identities
are analytic dependencies, not proved by the supporting Lean file.

## Uniform quartic exponential integrability
Write V_N=V_N^4(1). The Wick quartic is bounded below by -6v_N^2
pointwise, since H_4(x,v)+6v^2=(x^2-3v)^2.
For N=2^k the square variance is <=mu^-1+8(1+k).
For the spatial-only cutoff the additional temporal tail variance
is <=2(2N+1)/N<=6, using the sum of n^-2 for |n|>N.
Thus either cutoff at radius <=2^k has
V_N>=-U_k/2, where U_k=12(mu^-1+14+8k)^2.

For any larger radius, compare to the cutoff at 2^k in the same
family. If V_N<-U_k then the difference exceeds U_k/2 in absolute
value. Hypercontractivity for the fourth chaos at p=2k^3 gives
P(V_N<-U_k) <= [2(p-1)^2 C (11/12)^k/U_k]^p.
For k>=80 the majorant 8 C k^6 (11/12)^k decreases
(the ratio is <= (81/80)^6*11/12 <1). Search by doubling
until it is <=1/2. The resulting K can be increased so that
lambda U_(k+1)<=k^3/2 for every k>=K, since
U_(k+1)<=12(mu^-1+30)^2 k^2 for k>=1.
Then P(V_N<-U_k)<=2^(-2k^3) uniformly over both cutoff families.
Splitting the negative tail into intervals [U_k,U_(k+1)] yields
    E exp(lambda max(0,-V_N)) <= exp(lambda U_K)+1,
using exp(k^3/2)<=2^(k^3) and sum_(k>=K) 2^(-k^3)<=1.
Fatou along an almost surely convergent subsequence gives the
same estimate for the L2 limit V. Bounds can be extremely large;
the routine reports the rational exponent, not a huge materialized
number. This is finite-volume Nelson-type integrability.

## Gibbs cutoff removal and reflection
For lambda>=0 the normalized density exp(-lambda V_N)/Z_N relative
to the common Gaussian reference defines a probability measure
on the full distribution space. Jensen gives Z_N>=1 and Z>=1
because the interactions have mean zero. By the elementary
exponential difference inequality, Cauchy-Schwarz and the uniform
moment bound at 2lambda,
    ||exp(-lambda V_N)-exp(-lambda V)||_1
      <= 4 lambda C exp(lambda U_K-k/12).
Normalization gives total variation at most this unnormalized L1
error. This proves convergence of the weighted reference laws in
total variation at fixed volume, hence weak convergence and tightness.
The actual projected field laws also converge weakly, by the common
Gaussian coupling and uniform L2 bounds on the weights. No claim of
TV convergence of finite-dimensional field projections to a
distribution-valued law is made. For a prescribed TV tolerance the
engine returns a sufficient dyadic level, using exp(-s)<=1/(1+s)
for s>=0. The modulus is deliberately conservative and may be far
beyond practical computation.

A sharp temporal Fourier cutoff is not assumed reflection positive.
Use instead a spatial-only projection. Each retained real spatial
mode is an independent massive Gaussian loop in the temporal circle,
with covariance proportional to the Green kernel of
-d_t^2+mu+|k_spatial|^2. It is the periodic Gaussian Markov bridge:
conditioning on the two boundary values at t=0 and pi gives
independent reflected halves with identical conditional laws.
The local Wick interaction splits into equal reflected half
functionals, so the reflected quadratic form under the tilted law
is the expectation of a conditional squared absolute value.
The spatial projections commute with temporal reflection and
preserve temporal support. The same factorization proves positivity
for bounded positive-half functionals of the full field under the
spatial-cutoff tilt, using independent unretained Gaussian modes
and the free Gaussian reflection positivity. The common Gibbs
TV limit therefore preserves positivity for every bounded
positive-half functional. For polynomial smeared tests use
truncation, Gaussian moments and the uniform exponential moments
to justify integrability and passage to the limit. The argument is
for reflection on the fixed torus, not the complete relativistic
Osterwalder-Schrader axioms or the infinite-volume limit.

## Verification
Three Python modules, nine regression methods, six supporting Lean
identities and seven-track TGA source integration are included.
Pinned Lean 4.14.0 / Mathlib replay uses strict warnings and sorryAx
rejection. The Lean contracts check elementary Wick and shell
inequalities, not the measure construction or hypercontractivity.
Canonical claim promotions remain zero. Infinite spatial volume,
four-dimensional renormalization, non-Abelian gauge measures,
relativistic reconstruction and the Yang-Mills mass gap remain
unresolved. No Millennium Prize proof claimed.

Run:
    python -m unittest discover -s tests -p 'test_distributional_wick.py' -v
