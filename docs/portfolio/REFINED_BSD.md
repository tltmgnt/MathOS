# Canonical heights, rank-one saturation and refined BSD invariants

## Scope and audit

Builds on PR #436, whose pinned workflow 46211874776 was queued
or running at audit. PR #433 passed all eleven workflows.
The existing split descent, rational point arithmetic, torsion
bound, modular Mellin coefficient and central value/derivative
engines are reused without changing their scope. This milestone
supports odd positive squarefree d<=99 and E_d: y²=x³-d²x.

## 1. Canonical height and pairing

For a reduced projective x-coordinate [X:Z] with Z>=0 and
gcd(X,Z)=1, define the naive height h=log max(|X|,Z).
Infinity has coordinate [1:0]. Use the canonical x-height
H(P)=lim_n 4^(-n) h(2^n P), the full x-height convention
used for the regulator diagonal (twice the height convention
associated to the origin divisor).

The duplication map on x is represented by homogeneous forms

    F=(X²+d²Z²)²,
    G=4XZ(X²-d²Z²).

The point at infinity and the three rational 2-torsion points
are covered by the projective formula. For M=max(|X|,Z),
F>=M^4 and max(|F|,|G|)<=max((1+d²)²,4(1+d²))*M^4.
The common gcd of F and G divides 4*d^4. Indeed, a prime
dividing Z cannot divide F. An odd prime not dividing d
cannot divide both F and G: if it divides F then X and Z
are units, and X²=-d²Z² forces X²-d²Z² to be a unit.
For an odd prime p|d, Z is a unit if p divides F and X.
If v_p(X)>1, F has valuation four. If v_p(X)=1, either
F has valuation four or X²+d²Z² has additional cancellation;
in the latter case X²-d²Z² has valuation exactly two and G
has valuation three. At 2, odd d and primitive X,Z imply
F is odd unless X,Z are both odd, in which case F has
valuation two. This also handles zero values of G directly
through the valuation of F.

Thus for every point,

    -C <= h(2P)-4h(P) <= D,
    C=log(4*d^4), D=log(max((1+d²)²,4(1+d²))).

Telescoping gives

    4^(-n) h(2^n P)-C/(3*4^n) <= H(P)
      <= 4^(-n) h(2^n P)+D/(3*4^n).

The engine computes exact rational repeated doubling and outward
logarithm intervals. It uses the classical nonnegativity,
quadraticity and torsion kernel of canonical heights, clamps
the lower bound at zero and recognizes points doubling to
infinity exactly. Depth is capped at seven; coordinates can
grow very quickly.

The bilinear pairing is (H(P+Q)-H(P)-H(Q))/2. Its diagonal
is H(P). For at most four supplied points, interval products
and signed permutations enclose the determinant; a positive
lower bound proves independence modulo torsion by positive
definiteness of the canonical height pairing. The determinant
is the full regulator only if the points are a full integral
basis modulo torsion. Reference for height normalization and
regulator: Cremona, Algorithms for Modular Elliptic Curves,
section 3.4, https://wstein.org/edu/Fall2003/252/references/cremona-algs/Cremona-Algorithms_for_modular_elliptic_curves.pdf

## 2. Rank-one saturation

Require an independently matching exact algebraic rank of one
from split descent and a supplied non-torsion point P. If it
does not generate modulo torsion, P=mQ+T for an integer
|m|>=2 and torsion T. Then H(Q)<=H(P)/4 by quadraticity.
The height bound at n=0 implies

    h(Q)<=H(Q)+C/3<=H(P)_upper/4+C/3.

Exponentiating outward supplies an integer upper bound on
max(|numerator x(Q)|,denominator x(Q)). The checker exhaustively
enumerates primitive numerator/positive denominator pairs,
and tests whether x³-d²x is a nonnegative rational square.
Only one sign of y is needed since height and torsion status
are unchanged under negation. The existing rational torsion
divisor bound detects torsion by scalar multiplication.
If all non-torsion points in this finite search have height
lower bound strictly above H(P)_upper/4, a smaller generator
cannot exist. Otherwise the certificate is inconclusive.
The search is capped at 512; no general higher-rank
saturation is inferred.

## 3. Period and local invariants

The minimal model discriminant is 64*d^6 with valuation six
at every bad prime, so no integral model can lower it by
a positive multiple of twelve. The differential is dx/(2y).
There are two real connected components. The total real
period (both components) is

    Omega = 2*pi / AGM(sqrt(2d),sqrt(d)).

For the unbounded component, substitute x=d+2d*t² and then
t=tan(theta) in the integral from d to infinity of
dx/sqrt(x(x²-d²)); equivalently the complete elliptic integral
formula gives the least positive real period pi/AGM.
The other component has equal Haar mass by translation.
The classical arithmetic-geometric mean integral identity
is an explicit dependency. Exact dyadic square-root and
Machin pi intervals enclose the AGM between its geometric
and arithmetic iterates, then enclose the period by division.

The restricted Tate algorithm at p=2 translates the singular
point via x=X+1, giving a2=3, a4=3-d², a6=1-d² and
b8=4*a2*a6-a4². The additive model has a6 divisible by 4,
b8 valuation two, hence type III and Tamagawa factor two
by the classical Tate algorithm. For odd p|d, v_p(d)=1,
the additive model reaches the I0* branch with cubic
T³-(d/p)² T, three distinct roots 0,+/-d/p modulo p.
Thus the component group has order four. All other primes
are good. The checker records these arithmetic branch
witnesses, not a general implementation of Tate's algorithm.

## 4. Sha[2] and the refined quotient

By the classical Kummer exact sequence,

    0 -> E(Q)/2E(Q) -> Sel_2(E/Q) -> Sha(E/Q)[2] -> 0.

Every Selmer class satisfies the same squareclass support,
real sign and necessary finite local congruence conditions
used in the split descent engine: local solubility gives
primitive local coordinates which reduce modulo p^k. The
surviving candidate count M thus bounds the Selmer
dimension by floor(log2 M). Using the proven rank lower
bound r0, the Sha[2] dimension is at most floor(log2 M)-2-r0.
Zero upper bound proves trivial 2-torsion, not general Sha
finiteness or triviality of its odd-primary parts.

The refined quotient is computed only if analytic and
algebraic ranks agree, a full rank-zero or rank-one basis
is certified, and the full torsion subgroup is saturated.
The analytic L-function engine encloses L^(r)(1)/r!
for r=0 or 1. With the total real period, regulator R,
Tamagawa product C, and torsion order t, enclose

    Q_BSD = (L^(r)(1)/r!) * t² / (Omega * R * C).

Under the refined BSD identity and finiteness of Sha this
equals its order. The Cassels-Tate pairing for an elliptic
curve with its canonical principal polarization implies that
a finite Sha has square order. The checker lists compatible
positive squares in the quotient interval (odd squares only
when Sha[2] is trivial); it never asserts the actual order
from this numerical comparison. No refined BSD conclusion
or Sha finiteness is assumed in computing the quotient.
Reference for the formula and conventions:
https://www.wstein.org/books/bsd/bsd/node25.html

## 5. Verification

Ten new regression methods target height zero at torsion,
quadraticity, dependent and independent pairing determinants,
rank-one saturation for E_5, real period for E_1, local
Tamagawa factors, Sha[2] bounds, conditional rank-zero
quotient and forged certificate rejection. Six Lean contracts
check supporting duplication, height error, polarization,
index-square, AGM and quotient identities. Strict pinned
Lean/Mathlib verification and the seven-track TGA overlay
are updated. None of the canonical proof states is promoted.

The classical canonical height theory, Tate branches,
Kummer sequence, AGM formula, modularity and full refined
BSD identity are not end-to-end Lean refinements here.
The quotient uses BSD only as a conditional interpretation;
no general or specific actual Sha order proof is claimed.
The new regression targets require successful CI before
being reported as replayed outputs.

Run:

    python -m unittest discover -s tests -p 'test_refined_bsd.py' -v

In the pinned Mathlib checkout:

    lake env lean -DwarningAsError=true /path/to/MathOS/formal/RefinedBSD.lean
