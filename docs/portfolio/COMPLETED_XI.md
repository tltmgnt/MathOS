# Completed zeta, theta Mellin reconstruction and spectral positivity

## Audit

PR #424 passed all eleven workflows. PR #426's projective Python
regression step passed in 46209091014, with formal replay still
running at audit. PR #428's Python step failed in 46209617683 on
an overstrict singleton interval test at s=0: the interval did
contain the exact regularized value 1/2. Commit
ad6185cb8857f88ef89257b968da5611c1033bfa changes the test to
require containment and small width, not exact equality of
outward-rounded endpoints. The repair is incorporated here.
The updated CI must be checked independently. The audit examined
the regularized zeta rectangle, winding, first Li and rational
interval implementations.

## Theta and Gamma

For x>0 define theta(x)=sum over integers n of exp(-pi*n^2*x).
The classical Poisson summation identity gives
theta(x)=x^(-1/2) theta(1/x). Both sides are independently
enclosed using Machin pi intervals, integer square-root bounds
and the existing dyadic exponential routine. For n>N, write
n=N+1+j. Then n^2 >= (N+1)^2+(2N+3)j, so the omitted theta
tail is at most twice the leading exponential divided by
1-exp(-pi*x*(2N+3)). Use exp(v)>=1+v to bound the reciprocal
denominator by (1+v)/v with a positive lower bound on v.
Overlap is a consistency check, not a proof of Poisson summation.

For x=m+u, m a nonnegative integer, 0<u<=1, classical Gamma
log convexity and recurrence give

    N! (N+u)^(u-1) <= Gamma(N+u) <= N! N^(u-1).

The upper bound interpolates between Gamma(N) and Gamma(N+1).
The lower interpolates Gamma(N+1) between Gamma(N+u) and
Gamma(N+u+1) and uses recurrence. Divide by the exact product
of N factors (u+k), then multiply by the m factors needed
to reach x. This yields a positive-real Gamma interval; no
complex Gamma enclosure is asserted.

## Entire xi and functional equation

Put psi(x)=sum_{n>=1} exp(-pi*n^2*x). The classical theta
transformation and Mellin integral give the identity

    xi(s)=1/2+s(s-1) I(s)/2,
    I(s)=integral_1^infinity psi(x)
             [x^(s/2-1)+x^((1-s)/2-1)] dx.

For Re(s)>1, start from the absolutely convergent Gamma Mellin
integral for pi^(-s/2) Gamma(s/2) zeta(s). Split at 1 and use
theta inversion on the lower part. The elementary terms are
1/(s-1)-1/s, producing the constant 1/2 in xi. Exponential
decay gives local uniform convergence of I and all its
complex derivatives on compact s-sets. Thus this representation
defines an entire function agreeing with the classical completed
zeta. Swapping the two exponents proves xi(s)=xi(1-s), and
complex conjugation proves xi(conj(s))=conj(xi(s)). In particular
xi(1/2+it) is real and continuous, and xi(0)=xi(1)=1/2.
These classical analytic arguments are documented dependencies.

The numerical window is -3<=Re(s)<=4, |Im(s)|<=32. For each
integrand exp(-L x) x^(w+iv), L=pi*n^2, use cells of width 1/4,
center c>=9/8. Expand the normalized integrand at c with
a_0=1, a_-1=0. The differential equation
x f'(x)=(w+iv-L*x) f(x) gives the recurrence

    a_(j+1)=((w+iv-L*c-j)*a_j-L*a_(j-1))/(c*(j+1)).

Integrate the Taylor polynomial exactly on the symmetric cell;
odd terms integrate to zero. All coefficients and the center
value are enclosed by outward dyadic arithmetic. On the complex
circle of radius R=1/2 around c, the principal log is analytic,
|arg(z)|<=R/(c-R), and c-R<=|z|<=c+R. A bound on the modulus
of the full integrand is

    M=max(1,(c+R)^ceil(max(w,0)),(c-R)^(-ceil(max(-w,0))))
      * exp(-pi_lower*n^2*(c-R)+abs(v)*R/(c-R)).

Cauchy's coefficient estimate bounds the integrated remainder
after degree d by (1/4)*M*(1/4)^(d+1)/(1-1/4).
The computation uses a certified upper bound for M, not samples.

For x>=1, x^w<=exp(K*x) with K=max(0,ceil(w))<=1 in the
supported window. With pi>3 and n^2>=1+3(n-1),
the outer tail from T to infinity is at most

    (10/9)*exp(-(3-K)*T)/(3-K).

For omitted n>N put D=3(N+1)^2 and B=3(2N+3).
The integrated omitted tail from 1 to infinity is at most

    (1+1/B)*exp(-(D-K))/(D-K).

Adding the tails double-counts some error but is safe. On the
critical line the two integrands are conjugate, so only one
integral is computed and its real part doubled. The imaginary
part is exactly zero by the analytic symmetry. For real s,
the imaginary part is likewise zero.

The new sign-change certificate accepts only strict opposite
signs of the two real xi intervals. The intermediate-value
theorem then proves at least one actual critical-line zeta
zero strictly between the supplied positive ordinates.
The regression targets 14 and 15. Until the regression runs
successfully this is an implementation target, not a reported
verified result. It does not establish simplicity, uniqueness
or a zero census, and does not exclude off-line zeros.

## Actual second Li coefficient

Li's classical formula at n=2 gives
lambda_2=2(log xi)'(1)+(log xi)''(1). The identity above
reduces it to

    lambda_2=4 I(1)+2 I'(1)-I(1)^2.

On real s in [0,2], both exponents in I are nonpositive.
Each third derivative contributes a factor (log x/2)^3.
Since log x<=x on x>=1 and psi(x)<=(10/9)exp(-3x),

    |I'''(s)| <= (10/9)*(1/4)*integral_0^infinity
                  x^3 exp(-3x) dx < 1.

Use an exact rational centered difference with step h in (0,1],
and widen its interval by h^2/6 using Taylor's theorem.
This gives a rational enclosure of the actual second coefficient
without assuming RH or selecting a list of zeros. The test
targets positivity at h=1/100. Finite positivity, even if
confirmed, does not prove the all-index criterion.

## Synthetic trace-class determinant

On l2 of positive integers take A=diag(j^-2). This is trace
class since sum j^-2<=2. The Fredholm determinant of I+z^2 A
is the locally uniformly convergent product

    D(z)=prod_{j>=1}(1+z^2/j^2).

It is even, with zeros +/-i j. Retain the first N factors.
The omitted trace sum is <=1/N by integral comparison.
For u=|z|^2 the absolute difference from the partial determinant
is bounded by exp(2u)*(exp(u/N)-1), using the expansion of a
product and 1+x<=exp(x). Both partial product and tail are
enclosed rationally. This explicit synthetic determinant is
not xi, and no spectral correspondence is established.

## Verification and boundaries

Three engines, eleven regression methods and seven Lean contracts
are integrated into the pinned Lean 4.14.0 / Mathlib
4bbdccd9c5f862bf90ff12f0a9e2c8be032b9a84 workflow, with
warning-as-error and sorryAx checks. The contracts address
algebraic functional symmetry, conjugation, endpoint values,
the intermediate-value theorem, and supporting error and
determinant identities. They do not formalize Poisson summation,
Gamma log convexity, Cauchy estimates, the full analytic
continuation or the numerical implementation end to end.

The seven-track TGA overlay preserves all canonical proof states.
Full functional equation formalization, actual zero isolation
with uniqueness and complete counts, all-index Li or Weil
positivity, Hadamard factorization of actual xi, global zero
exclusion and independent Hilbert-Polya correspondence remain
open. No Millennium Prize solution is claimed.

Run:

```sh
python -m unittest discover -s tests -p 'test_completed_xi.py' -v
# In pinned Mathlib checkout:
lake env lean -DwarningAsError=true /path/to/MathOS/formal/CompletedXi.lean
```
