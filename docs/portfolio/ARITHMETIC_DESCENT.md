# Split elliptic descent and central L-function certificates

## Audit and scope

This milestone builds on PR #433. PR #430 passed all eleven workflows,
including the completed xi and second Li verification. PR #433's
eight zero-distribution Python regression methods passed in
46211203306, including local first-zero isolation and third Li
positivity; the final Lean replay was still in progress at audit.
The existing bsd_engine.py already supplied rational point operations,
good-reduction factors, finite coefficients and torsion divisibility
bounds. formal/ArithmeticGeometry.lean already connects short
Weierstrass invariants and the point group to Mathlib. The new engines
extend rather than replace them.

## 1. Split two-descent with rigorous upper and lower bounds

Take distinct integral roots e1<e2<e3 with sum zero, so
E: y^2=(x-e1)(x-e2)(x-e3) is nonsingular and in short form.
Use the classical full rational two-torsion descent injection

    E(Q)/2E(Q) -> (Q*/Q*^2)^3

whose coordinates are x-e_i with the product class trivial.
At the point (e_i,0), replace its zero coordinate by
(e_i-e_j)(e_i-e_k). At infinity all classes are trivial.
The image is a subgroup; by Mordell-Weil and the full rational
2-torsion, its dimension over F2 is r+2, where r is the rank.
This injection and cardinality identity are classical dependencies
rather than newly formalized here.

For each coordinate, a squarefree representative has prime support
in (e_i-e_j)(e_i-e_k). To see the necessity, at a prime outside
this product, negative valuation of x forces all three factors
to have the same negative valuation, even because their product
is a square. If x is integral at that prime and x-e_i has
positive valuation, the other two factors are units; hence the
positive valuation is even. Exceptional torsion images satisfy
the same support condition directly. On the real curve the
sign patterns are +++ or +-- in ordered root coordinates,
including the exceptional images. Thus the first squareclass
is positive, the second has either sign, and the third is
their product reduced modulo squares with its own support restriction.

The upper-bound sieve exhausts this finite candidate set.
For a rational point with nonzero coordinates, write
x-e_i=d_i (u_i/v)^2 with a common integer denominator and
primitive integer quadruple (v,u1,u2,u3). The torsion exceptions
still satisfy these equations by setting the zero numerator to
zero; infinity is represented by all d_i=1 and v=0.
Consequently, for every prime power p^k, there must be a solution of

    d_i u_i^2 + e_i v^2 = d_j u_j^2 + e_j v^2 (mod p^k)

with at least one of the four variables a unit modulo p.
The checker enumerates square and unit-square residue sets and
their exact intersections. It rejects only if no such solution
exists. Passing a finite collection of tests does not imply
p-adic or global solubility. In particular the surviving set
need not be a subgroup or the actual Selmer group.

If M candidates survive, 2^(r+2)<=M implies
r<=floor(log2 M)-2. Independently, rational points and the
three nonzero rational 2-torsion points are checked exactly;
their two squareclass coordinates are encoded in F2 and reduced
by XOR elimination. If their span has dimension d, then r>=d-2
(and r>=0). The lower bound does not assume that a supplied
point list generates Mordell-Weil. Equality of the bounds
determines the rank, not a full Mordell-Weil basis or a
regulator. No rank result is inferred solely from local factors.

The regression targets E_1: y^2=x^3-x (four candidates, rank 0)
and E_5: y^2=x^3-25x (eight surviving candidates at moduli
16,27,25; independent class from (25/4,75/8), rank 1).
These are established classical examples, not novelty claims.
Resource caps: integral roots of magnitude at most 10000,
nine support primes, 256 points, prime <=31 and p^k<=512.
Candidate enumeration grows exponentially in the number of primes.

## 2. Torsion saturation and Frobenius extension counts

The torsion subgroup checker verifies every rational coordinate,
requires infinity and distinct points, and reconstructs the
entire addition table. A finite nonempty subset containing
identity and closed under addition is a subgroup of the point
group, so every member is torsion. The existing independent
good-prime reduction bound gives a positive integer B divisible
by the entire rational torsion order. If the subgroup order
equals B, it is the full torsion group. If not, the checker
does not assert completeness. The regression uses primes
7,11,19 on E_1 and the four rational 2-torsion elements.

For good reduction at p>=5, reuse the independently checkable
local factor with trace a. The classical Frobenius characteristic
polynomial X^2-a X+p gives power traces s0=2,s1=a,
s_k=a*s_(k-1)-p*s_(k-2). The extension count is
p^k+1-s_k. The checker checks squared extension Hasse bounds.
It uses the classical Frobenius theorem, not a finite-field
extension enumeration. Degree is capped at 256.

## 3. Actual congruent-curve central L-functions

For odd squarefree d in 1..99 use E_d: y^2=x^3-d^2*x.
The classical conductor is N=32*d^2, with additive reduction
at the primes dividing 2*d. The classical root number is +1
for d=1,3 mod 8 and -1 for d=5,7 mod 8. References for
these arithmetic inputs:

- W. Stein, The Birch and Swinnerton-Dyer Conjecture (Monday),
  https://wstein.org/simuw06/notes/notes/node8.html
- Root numbers and parity phenomena, Bulletin of the London
  Mathematical Society, doi:10.1112/blms.12931,
  congruent-number curve root-number formula.

Use the modularity theorem for rational elliptic curves, including
its weight-two cusp-form correspondence and functional equation.
These known theorems are explicit dependencies; this engine
does not prove modularity, run Tate's algorithm for arbitrary
models, or derive the root-number formula.

At odd good primes, including 3, exact quadratic residue counts
give a_p=p+1-#E(F_p). At the additive primes the Euler factor is
one. Multiplicativity and the local recurrence
a_(p^j)=a_p*a_(p^(j-1))-p*a_(p^(j-2)) at good primes produce
the finite full sequence a_n; at bad primes all positive
prime-power coefficients are zero. The classical Hasse bound
implies |a_n|<=tau(n)*sqrt(n)<=2n: the local coefficients
are sums of j+1 products of Frobenius roots of modulus sqrt(p),
and tau(n)<=2sqrt(n) by divisor pairing.

Put c=2*pi/sqrt(N), F(t)=sum a_n exp(-c*n*t), and let w
be the root number. Mellin transformation and the modular
functional equation split the completed L-function as

    Lambda(s)=c^(-s) Gamma(s) L(s)
             = integral_1^infinity F(t) (t^(s-1)+w*t^(1-s)) dt.

This is an entire continuation by exponential decay. At s=1,

    L(1)=(1+w)*sum a_n exp(-c*n)/n.

When w=-1, L(1)=0 exactly by the functional equation.
Differentiation of Lambda, followed by integration by parts
for each term, gives

    L'(1)=2*sum a_n E1(c*n)/n,
    E1(z)=integral_1^infinity exp(-z*t)/t dt.

For the positive sign the central value is enclosed directly.
For the negative sign the E1 integral is enclosed using
monotonicity of the integrand: uniform rational right sums
bound below and left sums bound above on [1,T], with the
positive omitted tail <=exp(-z*T)/(z*T). The interval
arithmetic uses existing Machin pi, integer square-root and
dyadic exponential enclosures; no floating-point samples are
used in certificates. If r is a rational upper bound on
exp(-c) strictly below one, truncating at n=M bounds the
central-value tail by 4*r^(M+1)/(1-r). For the derivative
multiply this bound by 1/c_lower, using E1(c*n)<=exp(-c*n)/(c*n).
All errors are added outward. Terms are capped at 512,
precision at 128 bits, quadrature endpoint at 64 and
subdivisions per unit at 64. Bounds may be inconclusive.

A central value interval excluding zero at positive sign
gives analytic rank 0; a derivative interval excluding zero
at negative sign gives analytic rank 1. The rank comparison
requires independently matching exact descent bounds; it
never treats numerical equality or a sign alone as rank.
The regression targets the positive L(1) of E_1 and the
positive L'(1) of E_5. Successful execution is required
before reporting newly verified certificate results.

## 4. Assurance and remaining obligations

Three engines, ten regression methods and seven scoped Lean
contracts are integrated into pinned Lean 4.14.0 and Mathlib
4bbdccd9c5f862bf90ff12f0a9e2c8be032b9a84, with strict warning
and sorryAx checks. The contracts verify supporting split
cubic, point, squareclass, homogeneous difference, nonvanishing
and odd-sign identities; they do not formalize the full descent,
Mordell-Weil, conductor, modularity or Mellin theorem end to end.

The seven-track TGA overlay and source fingerprints retain all
canonical states. No general Selmer or Tate-Shafarevich group
computation, canonical height/regulator computation, period and
Tamagawa comparison, refined BSD leading coefficient formula or
global rank theorem is claimed. The known rank-zero and rank-one
examples are scoped reconstructions, not new Millennium Prize
solutions.

Run:

    python -m unittest discover -s tests -p 'test_arithmetic_descent.py' -v

In the pinned Mathlib checkout:

    lake env lean -DwarningAsError=true /path/to/MathOS/formal/DescentLFunctions.lean
