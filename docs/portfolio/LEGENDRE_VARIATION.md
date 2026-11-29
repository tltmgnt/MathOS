# Legendre variations, monodromy and pointwise Hodge loci

## Audit and scope

This milestone extends draft PR #448. Its nine Hodge-period
Python regressions passed in pinned run 46226933627 at audit;
the final Lean replay was pending. The new branch is stacked,
not merged. No previous completed failure was identified at
initial audit. New verification is independent.

## 1. Legendre period system

For t in (0,1) take the smooth elliptic curve
E_t: y^2=x(x-1)(x-t), with discriminant 16*t^2*(1-t)^2.
Use the differential dx/(2y) and the marked cycles chosen so
that the periods are A=pi F(t) and B=i*pi F(1-t), where

    F(t)=sum_(n>=0) c_n*t^n,
    c_n=(binom(2n,n)/4^n)^2,
    c_(n+1)=((2n+1)/(2n+2))^2*c_n.

These are the classical complete elliptic integral identities.
For example, the real cycle is obtained by integrating between
0 and t and back on the other sheet. Substitution x=t*u
reduces its differential integral to the beta integral for
the hypergeometric function. The imaginary cycle gives the
complementary parameter. Mark the positive imaginary period.
The hypergeometric recurrence gives the Picard-Fuchs equation

    t(1-t) F''+(1-2t) F'-(1/4) F=0.

The complementary solution F(1-t) satisfies the same equation.
The first-order connection in the period/derivative frame is
Y'=M(t)Y, with

    M=[[0,1],[1/(4t(1-t)),(2t-1)/(t(1-t))]].

It is a rank-two period differential system on a
one-dimensional smooth base. The general Gauss-Manin
construction is a classical dependency; this is an explicit
connection matrix, not a general algebraic de Rham reduction.
Griffiths transversality in weight one is automatic because
F^0 is the full space. No higher-weight transversality
verification is implied.

Compute the first three jets by positive rational dyadic
interval series, with N terms n=0,...,N-1. Since c_n<=1, the
tail of derivative k=0,1,2 is bounded by

    t^(N-k) sum_(j>=0) (N+j)^k t^j.

The three sums use the geometric series and its first two
derivatives; powers and coefficients are enclosed outward.
Negate the first derivative for the complementary solution.
The recurrence proves the analytic differential identity;
the residual interval containing zero is a consistency check,
not a proof that arbitrary sampled functions satisfy the ODE.
Abel's Wronskian equation and the classical cusp asymptotic
give the normalized Wronskian

    W(F(t),F(1-t))=-1/(pi*t*(1-t)).

An independently enclosed negative Wronskian certifies
independence at the represented parameter. The periods and
ratio use the existing Machin pi and dyadic arithmetic.
Resource caps: rational parameter in [1/1000,999/1000],
4..4096 terms, 24..128 bits. Wide bounds can be inconclusive.

## 2. Degeneration and monodromy

Write r=F(1-t)/F(t), so the normalized lattice is
Z+i*r Z. The classical logarithmic hypergeometric connection
formula is

    pi F(1-t)=sum c_n*t^n*(log(16/t)-4*(H_(2n)-H_n)),

with H_0=0. Since 0<=H_(2n)-H_n<=1 and F(t)>=1,
one obtains the uniform bound

    -4*t/(1-t) <= pi*r-log(16/t) <= 0.

Thus the normalized logarithmic error tends to zero as
t tends to zero. The inequality is analytic and uniform,
not inferred from samples. The checker independently
encloses the difference and intersects with the bound.
The formula holds on the open unit interval; the numerical
routine retains the above parameter cap.

With marked period row (A,B), choose the standard positive
generators with actions by right multiplication:

    T0=[[1,2],[0,1]], T1=[[1,0],[-2,1]],
    Tinf=(T0*T1)^(-1).

The first two matrices follow from the logarithmic
connection formula at the corresponding punctures: the
log changes by 2*pi*i. The infinity generator uses the
ordered loop relation. Words (length <=128) are multiplied
exactly, allowing inverses, and determinant one is checked.
This uses the classical marking and local continuation,
not numerical transport along arbitrary paths.

At 0 and 1 the action U=T is unipotent, at infinity take
U=T^2 after a double base change. In each case N=U-I is
square zero of rank one, hence log U=N. Compute the kernel
and image by rational elimination and verify containment.
The centered weight-one monodromy filtration is

    W0=im N, W1=ker N, W2=V,

with dimensions (1,1,2). This is the explicit nilpotent
weight filtration in the represented two-dimensional
module, not a complete limiting mixed Hodge structure
with its limiting Hodge flag.

## 3. Pointwise Hodge loci on elliptic products

Let X=E_t times E_u, with normalized ratios i*r and i*s.
In the exterior Betti basis ordered 01,02,03,12,13,23,
the holomorphic 2-form is represented by

    (x1+i*r*y1) wedge (x2+i*s*y2).

For a rational degree-two class with coefficients (a,b,c,d,e,f),
the necessary and sufficient type-(1,1) condition is wedge
product zero with this form and its conjugate. Equivalently

    r*s*b-e=0, r*c+s*d=0.

The engine encloses these two residuals independently.
If either excludes zero, the class is not Hodge. An interval
containing zero does not prove equality.

Two projection divisors have classes (1,0,0,0,0,0) and
(0,0,0,0,0,1). For exact relations s/r=m/n, the map on
normalized tori (z1,z2)->z1+n*z2 is well-defined because
n*s=m*r. It is algebraic by the classical algebraicity
of complex elliptic group homomorphisms. Its pullback
of the point divisor has class

    (1,0,m,-n,0,m*n).

The code only recognizes three exact ratio witnesses:
equal parameters give m=n=1; the classical descending
Landen identity u=((1-sqrt(1-t))/(1+sqrt(1-t)))^2 gives
s=2*r, and the reversed relation gives s=r/2.
Square roots are tested as exact rational squares. At
t=u=1/2, the square lattice admits multiplication by i,
so the additional CM sum divisor has class (1,1,0,0,1,1).
Each accepted cycle coordinate vector is checked by exact
reconstruction of the input class. Inconsistent interval
data cause an error, not silent acceptance.

The regression targets t=3/4,u=1/9, whose Landen relation
has ratio two. This is a known isogeny example, not a new
Hodge conjecture case. The complementary pair t=1/4,
u=3/4 has reciprocal ratios, but its exact algebraic
relation is not among the implemented witnesses; a test
requires an inconclusive result for a class not represented
by the supported divisors. The engine is intentionally
incomplete. It does not characterize every isogeny,
compute an entire analytic or algebraic Hodge locus,
or establish general cycle deformation. On elliptic
products degree-two Hodge classes are already covered
by the classical Lefschetz (1,1) theorem.

## 4. Assurance

Three engines, nine regression methods and six supporting
Lean contracts are integrated in pinned Lean 4.14.0 and
Mathlib 4bbdccd9c5f862bf90ff12f0a9e2c8be032b9a84, with
warning-as-error and sorryAx rejection. Contracts check
supporting recurrence, discriminant, Wronskian, cusp
budget, isogeny residual and nilpotence identities.
They do not formalize elliptic integrals, the logarithmic
connection formula, Landen identities or geometric
comparison theorems end to end.

Seven-track TGA source fingerprints and scoped relevance
are updated with zero canonical promotions. General
variations of Hodge structure, full limiting structures,
higher-dimensional families, complete Hodge loci and
arbitrary rational Hodge class realization remain open.
No Millennium Prize solution is claimed.

Run:
    python -m unittest discover -s tests -p 'test_legendre_variation.py' -v

In the pinned Mathlib checkout:
    lake env lean -DwarningAsError=true /path/to/MathOS/formal/LegendreVariation.lean
