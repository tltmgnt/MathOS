# Zero distribution, smoothed explicit formulas and spectral positivity

## Audit and verification status

PR #428's repaired pinned replay 46210028997 and all eleven
workflows passed. PR #430's pinned workflow 46210201981 passed,
including test_completed_xi.py and the strict CompletedXi Lean
replay. In particular the actual critical-line sign-change
regression on (14,15) and the actual second Li positivity
regression passed. The new work is stacked on #430; no merge
is performed. Its own verification must be checked independently.

## 1. Local actual zero isolation

Write c=1/2+it and take a closed disk of radius r<=1/2 in
0<=Re(s)<=1, |Im(s)|<=16 with positive imaginary part. The
entire xi Mellin representation from the preceding milestone
gives xi(s)=1/2+s(s-1) I(s)/2. On this strip, both real
exponents in I are nonpositive. For x>=1, psi(x) <=
(10/9)exp(-3x), and log(x)<=x-1. Differentiating the two
integrands k times in s multiplies by (+/- log(x)/2)^k.
Using exp(-3)<1/20 and integrating from 1 to infinity gives

    |I| <= 1/27,
    |I'| <= 1/162,
    |I''| <= 1/486.

For instance the general bound is
(20/9)*2^(-k)*exp(-3)*k!/3^(k+1).
Consequently

    |xi''(s)| <= 1/27 + 33/162 + (289/2)/486 < 1,

using |2s-1|<=33 and |s|,|s-1|<=17.

The function f(t)=xi(1/2+it) is real. Two rigorous point
enclosures at t and t+h give a forward-difference interval
for f'(t) widened by h/2, since |f''|<=1. The lower bound
d on |f'(t)| also bounds |xi'(c)| from below. Let a be a
certified upper bound on |f(t)|. On the boundary of the disk
the complex Taylor remainder gives

    |xi(c+z)-xi'(c) z| <= a+r^2/2.

If a+r^2/2 < r*d, Rouche's theorem gives exactly one zero
counted with multiplicity inside the disk. The zero is simple.
The symmetry xi(1-conj(s))=conj(xi(s)) preserves the disk;
uniqueness therefore forces Re(s)=1/2. The code returns an
inconclusive status if the strict budget fails, never a zero
count based on proximity alone. The regression targets center
14.134725, radius 0.0001. Its successful execution must be
confirmed before reporting the result as a verified certificate.
It is not a proof that there are no earlier zeros.

For bounded census comparison, require disjoint ordered disks
strictly inside a rectangular contour, replay each isolation,
and independently compute the contour winding from
zeta_winding.py. The regularized zeta and xi have identical
zeros in the supported half-plane Re(s)>-1: the trivial
zeros lie outside, and the removable values at 0 and 1 are
nonzero. If the total multiplicity equals the number of
successfully isolated simple zeros, there are no other zeros
inside that contour. A failed contour evaluation is inconclusive.
The present census regression is a zero-free contour benchmark,
not a nonzero full critical-strip census.

## 2. Smoothed explicit prime-zero formula

For real x>1 define psi_1(x)=sum_{n<=x}(x-n) Lambda(n).
The classical absolutely convergent integrated explicit
formula is

    psi_1(x)=x^2/2 - sum_rho x^(rho+1)/(rho(rho+1))
             - x log(2*pi) + zeta'(-1)/zeta(-1)
             - sum_{k>=1} x^(1-2k)/(2k(2k-1)).

Nontrivial zeros are counted with multiplicity. Apply the
centered second difference at x with step h>0 and x-h>1.
The two affine terms cancel; the pole term contributes h^2.
On the prime side the result is exactly

    sum_{p^j} max(0,h-|x-p^j|) log(p).

The checker computes this finite sum unconditionally by
exact prime-power enumeration and outward logarithmic
intervals. On the zero side it accepts ordered disjoint
positive-ordinate intervals and positive integer multiplicities.
The conditional hypothesis is that these exhaust the actual
positive-height zeros <=T and lie on the critical line.
Interval complex division encloses each contribution and
conjugation doubles its real part. The checker explicitly
does not validate this census hypothesis.

Suppose also the actual positive-height zero counting function
satisfies N(u)<=C*u*log(u) for every u>=T>=2. The classical
Riemann-von Mangoldt asymptotics motivate such a bound, but
the supplied constant and threshold are not verified here.
For the dyadic band [2^j T,2^(j+1) T], each summand has
absolute modulus <= (x+h)^2/(2^j T)^2 because 0<Re(rho)<1.
Sum the counting upper bounds over all bands. The sum over
positive ordinates is bounded by

    4 C (x+h)^2 (log T+2 log 2)/T.

Doubling for the conjugates and multiplying by the sum
of absolute second-difference coefficients (4) gives
the recorded tail budget. For the omitted trivial zeros
beyond K, use a=x-h>1:

    tail <= 2*a^(-2K-1)/(1-a^(-2)).

This follows by summing a geometric majorant for the four
absolute contributions, using 2k(2k-1)>=2.
The prime-side interval and conditional zero-side interval
are compared for overlap. Even overlap does not verify
the hypotheses or RH; disjointness indicates inconsistency
under the hypotheses and analytic dependencies. The
implementation does not assert an all-height zero count,
an unconditional explicit error term, or a new proof of
the classical explicit formula.

## 3. Finite Weil-type tests and actual third Li coefficient

For a real-coefficient polynomial P, a synthetic spectral
sector exp(z)=q*u with q>0, |u|=1, contributes

    Re(P(q*u) P(q^(-1)*conj(u))).

The exact rational unit-circle phases and positive sector
weights are inputs. On q=1 the contribution is |P(u)|^2,
and every such finite weighted test is nonnegative. For
P(X)=X-1, q=2 and u=1 the contribution is -1/2, also
for its reciprocal radial factor. This gives an explicit
off-line countermodel to finite positivity. These finite
exponential-polynomial tests are not an admissible
infinite Weil test class: no analytic decay or all-zero
sum convergence is asserted and no sector is identified
with an actual zeta zero.

For the actual third Li coefficient, use the Taylor
expansion of log xi(s) at s=1, writing v=s-1. Let

    A=I(1), B=I(1)+I'(1), C=I'(1)+I''(1)/2.
    L1=A, L2=B-A^2/2, L3=C-A*B+A^3/3.

The classical Li formula gives lambda_3=3 L1+6 L2+3 L3.
On real s in [0,2] the same Mellin bounds, using
log x<=x, give |I'''| and |I''''| <=1 (integrate
(20/9)*2^(-k)*x^k*exp(-3x) from zero to infinity).
Centered first and second differences are widened by
h^2/6 and h^2/12, respectively. Three independently
enclosed actual Mellin integrals then yield an interval
for lambda_3. No assumption of RH is used. Its
positivity regression is new and requires verification.
Even three strictly positive Li coefficients do not
establish positivity for all indices.

## 4. Assurance and remaining obligations

Three engines, eight regression methods and seven scoped
Lean contracts are integrated in the pinned Lean 4.14.0 /
Mathlib 4bbdccd9c5f862bf90ff12f0a9e2c8be032b9a84 workflow,
with warning-as-error and sorryAx rejection. The Lean
statements check supporting strict budgets, critical-line
reflection, count identities, affine cancellation and
finite positivity. The analytic Taylor/Rouche/explicit
formula/Li theorems remain documented dependencies rather
than end-to-end formal refinement.

The seven-track TGA overlay and source fingerprints
are updated without canonical promotions. Complete
critical-strip and all-height zero counting, a verified
global counting majorant, admissible all-zero Weil
positivity, all-index Li positivity, actual xi Hadamard
reconstruction and independent spectral correspondence
remain open implementation obligations. No Millennium
Prize solution is claimed.

Run:

    python -m unittest discover -s tests -p 'test_zero_distribution.py' -v

In the pinned Mathlib checkout:

    lake env lean -DwarningAsError=true /path/to/MathOS/formal/ZeroDistribution.lean
