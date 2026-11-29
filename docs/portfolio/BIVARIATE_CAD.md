# Bivariate cylindrical algebraic decomposition

This milestone extends REAL_ALGEBRAIC_QE.md to two ordered real
variables and either existential or universal quantification at each
level. It uses exact rational projection and algebraic sample lifting,
not numerical root finding. It is a two-dimensional implementation,
not arbitrary-dimensional CAD.

## Representation and projection

The input consists of rational polynomials in (x,y), using sparse
terms with powers [i,j], and a DNF of polynomial sign atoms.
The variable x is outermost. Quantifiers are supplied in order:
["forall","exists"] means forall x exists y.

Group each polynomial as a polynomial in y with coefficients in
Q[x]. Over the rational-function field Q(x), compute each
squarefree part and their monic least common multiple U(y), using
Euclidean division and GCD. Unlike a projection that assumes
generic degrees without verifying them, this implementation records
the nonconstant numerator and denominator factors of every nonzero
rational-function coefficient created in this computation, including
the input coefficients. Factors are normalized to monic polynomials
and deduplicated. They need not be irreducible.

The Euclidean resultant of two polynomials in y is also available
as a polynomial in x. For degrees m>=n>0, remainder r of f by g,
and nonzero r of degree k, the recursion is

    Res(f,g)=(-1)^(m*n) lc(g)^(m-k) Res(g,r).

The constant and zero cases terminate the recursion. The projection
also computes Res(U,U'), including its nonzero numerator and
denominator among the exceptional factors; for monic U this is
the discriminant up to sign. No symbolic factorization into
irreducible polynomials or floating point SDP is assumed.

On each open base interval containing no roots of the exceptional
factors, all recorded field operations specialize: divisors remain
nonzero, nonzero coefficients retain their degrees, and exact zero
identities remain zero. Thus the specialized squarefree parts and
their union have the same degrees, and U stays monic and squarefree.
Its distinct real roots form ordered continuous sections over that
interval. This follows from continuity of simple roots, the local
implicit function theorem, and local Cauchy bounds preventing
roots escaping to infinity at interior points. Each specialized
squarefree part divides U; its root membership cannot switch between
the separated sections without a collision or degree change.
Consequently every original polynomial has constant sign on each
section and each intervening open sector. Signs cannot change in
the absence of a zero, and these sections and sectors are connected.
This is the projection soundness argument; it is documented rather
than fully formalized in Lean.

At roots of the projection factors, none of the generic division
assumptions are used. The implementation specializes the original
polynomials afresh, allowing leading coefficients to vanish,
degrees to drop, or entire polynomials to become zero. Such base
cells are singletons, so no higher-dimensional nullification
assumption is required.

## Algebraic sample arithmetic and lifting

Isolate the distinct roots of the projection union using the
earlier exact Sturm method. For an open base cell, substitute a
rational sample. For a singleton base cell, let alpha be the unique
root of a squarefree rational polynomial P in a certified rational
interval. Elements of Q(alpha) are evaluated rational functions
n(alpha)/d(alpha). Reduce numerator and denominator polynomials
modulo P, check that the denominator does not vanish at alpha,
and normalize by a rational polynomial GCD. P need not be
irreducible, because vanishing is tested at the selected root,
not merely by syntactic equality modulo P.

To determine the sign of a polynomial at alpha, first count the
roots of gcd(P,n) in the isolating interval. If there is a root,
the value is zero. Otherwise refine the interval around alpha
until exact rational interval evaluation excludes zero. Since
n(alpha) is nonzero and polynomial evaluation is continuous, this
terminates. A rational function's sign is the product of the
numerator and denominator signs. No rounded algebraic coefficient
is used in Euclidean division or sign decisions.

At each base sample, form the squarefree union of the specialized
polynomials in y. Construct the Sturm chain over the ordered
coefficient field, choose a rational Cauchy bound by doubling,
and isolate its roots in rational intervals. Root signs are
determined using GCD counts and open-sector signs by rational
samples, as in the univariate engine. A root in an algebraic
fiber is specified by the base root representation, the union
of specialized input polynomials (reconstructible from the
inputs) and its fiber isolating interval. Thus even a tower
such as x=sqrt(2), y=sqrt(x) can be represented exactly.
This is internal ordered field arithmetic for lifting, not a
standalone general algebraic-number field API.

## Quantifier elimination and replay

Compute the truth of the DNF on every fiber cell. Apply the
inner quantifier to each stack, then the outer quantifier to
the base cells. All four combinations of existential and
universal quantification are supported for closed formulas.
The certificate retains the projection factors, base polynomial,
base intervals, specialized degrees, fiber intervals, sign
vectors and truth values. The verifier reconstructs projection
and lifting arithmetic and validates supplied root covers
against exact Sturm counts rather than repeating root isolation.
The complete sign table supports inspection of algebraic witnesses
and counterexamples, as well as truth under alternating quantifiers.

```python
from mathos.research import bivariate_cad as c

# forall x exists y: y^2=x^2
f = [{"powers":[0,2],"coefficient":"1"},
     {"powers":[2,0],"coefficient":"-1"}]
formula = [[[0,"="]]]
q = ["forall","exists"]
w = c.decide([f],formula,q)
assert w["truth"]
assert c.verify([f],formula,q,8,w)
```

Replacing x^2 by x makes the statement false, as the negative
base interval has no real fiber root. The reverse alternation
exists x forall y is evaluated by the same stack mechanism.
There are no free parameters in the output formula; this is
decision of closed two-variable quantified sentences.

## Semialgebraic implication adapter

nonnegative_on_set(g,h,f,bits) decides whether g_i>=0, h_j=0,
f<0 has a solution in the two real coordinates. It reports a
counterexample or nonnegativity on the set (including vacuous
truth on an empty set). verify_nonnegative independently replays
the root-cover evidence. The adapter accepts the same sparse
bivariate polynomial format as NS_SEMIALGEBRAIC.md, without
requiring a rational feasible point or an SOS proof. It is
not automatically admitted as a continuum PDE certificate.

## Assurance and complexity

```sh
python -m unittest discover -s tests -p 'test_bivariate_cad.py' -v
# In the pinned Mathlib checkout:
lake env lean /path/to/MathOS/formal/BivariateCAD.lean
```

Seven regression cases cover resultant identities, quantifier
alternation, irrational base and fiber roots, degree drop and
nullification, repeated and crossing roots, semialgebraic
implications, constants, large coefficients, and tamper rejection.
Six scoped Lean contracts cover specialization, denominator
clearing, sign bounds, nonvanishing products and alternating
quantifier logic. The classical Sturm, resultant, continuity and
cell invariance theorems and the Python implementation are not
end-to-end kernel refined. CI must confirm execution.

The algorithm has no fixed application-level polynomial degree,
root count, coefficient size or precision cap. The projection
deliberately over-approximates exceptional factors; intermediate
rational function growth, Euclidean division and stack size may
be expensive. Finite resources remain constraints. General CAD
in three or more variables, quantified formulas with free
parameters, arbitrary-length quantifier alternation and full
formal refinement remain outstanding. No Millennium Prize
solution is claimed.
