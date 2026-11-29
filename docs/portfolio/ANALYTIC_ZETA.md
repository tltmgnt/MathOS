# Analytic zeta continuation, contour counting and spectral correspondence benchmarks

## Audit and scope

PR #424 passed all eleven workflows, including the pinned Mathlib
replay 46208438847. PR #426's new workflow 46209091014 was queued
at initial audit. This branch builds on #426. The targeted audit
examined riemann_engine.py (point enclosures via Dirichlet and eta
series), analytic_intervals.py (outward dyadic arithmetic), the
existing synthetic finite-prefix Li obstruction and the seven-track
TGA overlay. The new rectangle enclosures and contour winding
algorithm are different from point tests or main-term estimates
for the number of zeros. The first Li coefficient is now enclosed
by rational arithmetic rather than floating-point sanity checks.

## 1. Regularized continuation to Re(s)>-1

For f(x)=x^(-s), composite trapezoid summation gives, initially
for Re(s)>1,

    zeta(s) = sum_{n=1}^{N-1} n^(-s)
            + (1/2) N^(-s) + N^(1-s)/(s-1) + R_N(s).

On each unit interval [n,n+1], the trapezoid error is the integral
of f'' against (x-n)(n+1-x)/2. This kernel is bounded by 1/8;
the sign convention here is trapezoid minus integral. Since
f''(x)=s(s+1)x^(-s-2), the resulting remainder is locally uniformly
convergent and holomorphic on Re(s)>-1. For sigma=Re(s)>-1,

    |R_N(s)| <= |s(s+1)| N^(-sigma-1)/(8(sigma+1)).

The displayed formula thus gives the meromorphic continuation
on this half-plane, using analytic uniqueness. Regularize the
simple pole by defining F(s)=(s-1)zeta(s), so

    F(s) = (s-1)(sum_{n<N} n^(-s) + N^(-s)/2 + R_N(s))
           + N^(1-s).

It is holomorphic throughout the supported half-plane and F(1)=1.
In particular the pole is not counted as a zero. This is not a
construction of the entire global meromorphic continuation or
a formal proof of the zeta functional equation.

For a closed rectangle [a,b]+i[c,d], a>-1, interval exponentials
and trigonometric functions enclose each term for every point
of the rectangle simultaneously. Bound |s| and |s+1| by the
sum of the maximal absolute real and imaginary coordinates,
and use N^(-a-1)/(a+1) for the remainder. The resulting rational
rectangle encloses F everywhere on the input rectangle. If at
least one coordinate interval excludes zero, all points in
that rectangle are zero-free for F. A box containing zero is
inconclusive. The numerical engine uses the stated analytic
trapezoid theorem; the Lean contracts are not its full refinement.

## 2. Certified bounded zero counts

For a positively oriented rectangle of positive area in the
supported half-plane, subdivide each edge adaptively. Evaluate
the two endpoints and choose rational polygon vertices as the
midpoints of their image enclosures. For each subsegment,
form a convex image enclosure containing both its entire
analytic image and these polygon vertices. If the enclosure
excludes the origin, straight-line interpolation from the analytic
image to the polygon edge never meets zero. Consistent shared
vertices join the homotopies around the closed contour.

The exact signed crossing count of the positive real ray is
the winding number of the rational polygon. For an upward
crossing of the horizontal axis, the sign of x*v-u*y
determines whether the intersection is on the positive real
ray. Downward crossings have the reverse sign. Half-open
endpoint conditions avoid counting a vertex twice. Since the
polygon stays away from the origin, its winding equals that
of the analytic image. By the argument principle this is the
number of zeros of F inside the rectangle, with multiplicity.
No pole contributes and F(1)=1.

If any segment cannot be resolved within the caller's depth
budget, return inconclusive and zero_count=None. Resource
limits include terms 1..4096, precision 8..256 bits, and
subdivision depth 0..12. The direct interval summation can be
expensive or too wide near actual zeros, especially at high
imaginary heights. The tests exercise a small contour around
the former pole, and a deliberately unresolved contour.
They do not assert a verified census of critical-strip zeros
or a nonzero winding on an actual zeta contour. A polygon-only
test separately exercises both winding orientations.

## 3. Euler product and prime-power arithmetic

For Re(s)>1, the classical absolutely convergent Euler product
gives zeta(s)=prod_p (1-p^(-s))^(-1). Retaining primes <=N
gives a product whose expansion includes every integer with all
prime divisors <=N. Every omitted integer exceeds N, so the
absolute difference from zeta is bounded by

    N^(1-sigma)/(sigma-1).

Similarly the negative logarithmic derivative is

    -zeta'(s)/zeta(s) = sum_p log(p) p^(-s)/(1-p^(-s)).

The omitted prime powers exceed N and their coefficients satisfy
Lambda(n)<=log(n). For N>=3 and sigma>1, log(x)x^(-sigma)
decreases for x>=N, yielding the omitted tail bound

    N^(1-sigma) [log(N)/(sigma-1)+1/(sigma-1)^2].

The code encloses both finite complex products and logarithmic
derivatives using existing rational interval arithmetic, with
division refused when an Euler factor cannot be resolved.
Exact prime enumeration and prime-power support also give a
rational enclosure of the finite Chebyshev function
psi(N)=sum_{p^k<=N} log(p). These are prime-side certificates,
not the explicit prime-zero formula or an asymptotic bound
equivalent to RH.

## 4. Actual first Li coefficient and synthetic determinant

Use the classical identity

    lambda_1 = 1 + gamma/2 - log(4*pi)/2.

Euler's constant satisfies H_N-log N-1/N <= gamma <= H_N-log N,
by comparing the harmonic sum and logarithmic integral.
Machin's identity pi=16 arctan(1/5)-4 arctan(1/239) together
with alternating-series remainders encloses pi rationally.
Logarithms of positive rational endpoints are obtained as
differences of certified integer logarithms. Outward interval
arithmetic encloses the actual first Li coefficient; at the
tested terms and precision it is expected to certify positivity.
This gives no all-index Li positivity statement.

Separately, for supplied positive rational ordinates gamma_j,
construct the even polynomial

    D(z)=prod_j (z^2+gamma_j^2), z=s-1/2.

The roots occur at +/-i gamma_j with their specified
multiplicities, and the polynomial is even. This is a finite
synthetic spectral determinant of a prescribed diagonal
spectrum. It is not the completed zeta function xi. An actual
Hilbert-Polya route would require an independently constructed
self-adjoint operator, a valid global determinant/regularization,
and an exhaustive multiplicity-preserving identity with xi.
Selecting ordinates in advance or matching finitely many zeros
does not supply any of these bridges.

## 5. Assurance and remaining research gaps

Four engines, eleven regression methods and seven scoped Lean
contracts are integrated into the pinned Lean 4.14.0 / Mathlib
4bbdccd9c5f862bf90ff12f0a9e2c8be032b9a84 workflow with strict
warnings and sorryAx rejection. The Lean file verifies supporting
coordinate separation, convex interpolation, algebraic pole
regularization, interval-error and positivity implications.
The full analytic continuation, contour homotopy/argument
principle and actual first Li formula remain documented
mathematical dependencies.

The seven-track TGA overlay records new scoped analytic support,
especially for RH and L-function techniques for BSD, without
canonical proof promotions. Full functional equation refinement,
Hadamard factorization, prime-zero explicit formulas, global
zero exclusion, all-index Li positivity and an independent
spectral correspondence remain outstanding. No Millennium Prize
solution is claimed.

Run:

```sh
python -m unittest discover -s tests -p 'test_analytic_zeta.py' -v
# In pinned Mathlib checkout:
lake env lean -DwarningAsError=true /path/to/MathOS/formal/AnalyticZeta.lean
```
