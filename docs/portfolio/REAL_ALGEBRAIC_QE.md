# Exact real algebraic root isolation and univariate quantifier elimination

This milestone complements the rational SOS and preordering search in
NS_SEMIALGEBRAIC.md with a terminating exact decision procedure for
parameter-free formulas in one real variable. It can return irrational
algebraic witnesses, even on equality-constrained sets having no
rational points. It does not implement multivariate CAD or general
quantifier alternation.

## Polynomial and algebraic-number representation

Use the existing sparse term representation, with exactly one
nonnegative integer exponent per monomial and rational coefficients.
Zero, constants and repeated roots are supported. All polynomial
operations use rational arithmetic: Euclidean division with
remainder, monic GCD, derivative, squarefree part and multiplication.
The squarefree union polynomial U is the least common multiple of
the squarefree parts of all nonzero input polynomials. Its roots
are exactly the union of their distinct roots. The zero polynomial
has constant sign zero and contributes no roots to this partition.
U is one if there are no nonconstant input polynomials.

A real algebraic root is represented by U and a pair of rational
nonroot endpoints (a,b) containing exactly one root, with an index
in the sorted real root list. This representation needs neither a
minimal polynomial nor a decimal approximation. Different roots of
the same polynomial have disjoint intervals (adjacent intervals
may share a nonroot endpoint). It is not a general arithmetic field
implementation for algebraic numbers.

## Sturm root isolation and replay

For a nonzero squarefree polynomial U, construct the Sturm sequence
U, U', and successive negative Euclidean remainders. A positive
rescaling of a remainder is allowed since it does not change signs
or the Sturm property. At nonroot endpoints a<b the difference of
sign variations, after zeros are removed, counts the distinct real
roots in (a,b), by Sturm's theorem.

The strict rational Cauchy bound
B=2+max |a_i/a_d| encloses all real roots in (-B,B).
Use a stack of intervals with exact root counts; discard zero-count
intervals, split any remaining interval until its count is one and
its width is at most 2^(-bits). If a midpoint is itself a root,
choose a nonroot rational point in the central half, testing
distinct points approaching the midpoint. A nonzero polynomial
has finitely many roots, so the split search terminates. Each
child interval has at most three quarters of the parent width.
Distinct real roots have positive separation, so for every finite
input and finite requested precision the isolation terminates,
subject to finite computing resources. No root spacing assumption,
floating point arithmetic or prescribed recursion-depth limit is used.

The verifier reconstructs U and its Sturm chain, checks every supplied
interval's count, width and nonroot endpoints, and checks that the
ordered intervals cover exactly the total count in (-B,B). It does
not need to repeat the isolation search. This makes a root cover
independently replayable.

## Exact sign determination and quantified formulas

The ordered roots partition the real line into singleton root cells
and open intervals, including both unbounded intervals. Rational
samples are chosen between consecutive isolating intervals, or outside
the extreme intervals. The sign of each input polynomial is constant
on each open cell. For a root of U, compute gcd(U,f). A Sturm count
of one for this gcd on the isolating interval means f vanishes at
that root. Otherwise f has no root there and its sign equals the
sign at the rational endpoint. This avoids evaluating a rounded
irrational root. Zero and constant inputs are treated exactly.

A formula is a disjunction of conjunctions (DNF). Each atom is
[index, relation], referring to a polynomial in the ordered input
list and one of <, <=, =, !=, >=, > against zero. An empty
disjunction is false and an empty conjunction is true. Any finite
Boolean combination of univariate rational polynomial sign atoms
can be represented in DNF. The engine computes the truth value
on every cell. An existential quantifier is true if any cell
satisfies the formula; a universal quantifier is true if every
cell satisfies it. For a true existential or false universal,
the certificate identifies a witness cell. On an open cell the
witness is a rational sample; on a root cell it is the exact
algebraic-number representation.

```python
from mathos.research import real_algebraic_qe as a
f = [{"powers":[2],"coefficient":"1"},
     {"powers":[0],"coefficient":"-2"}]
x = [{"powers":[1],"coefficient":"1"}]
formula = [[[0,"="],[1,">"]]]
c = a.decide([f,x],formula,"exists",80)
assert c["truth"]
assert c["cells"][c["witness_cell"]]["kind"] == "root"
assert a.verify([f,x],formula,"exists",80,c)
```

This gives the positive square root of two as an exact witness
to x^2=2 and x>0, rather than a rational approximation.

## Semialgebraic integration

nonnegative_on_set(inequalities,equalities,target,bits) checks
whether the conjunction g_i>=0, h_j=0 and target<0 has a real
solution. An existential witness refutes the proposed inequality;
false means the inequality holds everywhere on the specified
set, including vacuous truth on an empty set. It accepts the
same univariate term representation as the preordering engine,
without requiring an SOS identity or a rational feasible point.

```python
g = [x,[{"powers":[0],"coefficient":"1"},
        {"powers":[1],"coefficient":"-1"}]]
target = [{"powers":[1],"coefficient":"1"},
          {"powers":[2],"coefficient":"-1"}]
c = a.nonnegative_on_set(g,[],target)
assert c["status"] == "nonnegative_on_set"
assert a.verify_nonnegative(g,[],target,16,c)
```

This is a standalone exact decision route for one-coordinate
semialgebraic obligations. It does not automatically admit a new
PDE certificate or change the existing persistent research scheduler.
It is useful for univariate barriers, constrained Lyapunov candidates,
and refuting scalar inequality templates.

## Verification and boundaries

```sh
python -m unittest discover -s tests -p 'test_real_algebraic_qe.py' -v
# From the pinned Mathlib checkout:
lake env lean /path/to/MathOS/formal/RealAlgebraicQE.lean
```

Seven regression cases cover irrational witnesses, shared and
repeated roots, zero and constant polynomials, strict signs,
disjunctions, universal counterexamples, roots separated by
2^-80, 500-bit precision, coefficients of order 10^160,
semialgebraic implications and malformed/tampered evidence.
Six scoped Lean contracts cover positive rescaling, the
Sturm neighbor identity, factor roots, ordered isolating
intervals and quantified-cell reasoning. The full Sturm
theorem, Cauchy bound, algebraic polynomial operations and
cell partition soundness are classical mathematical dependencies;
the Python implementation is not end-to-end kernel refined.
CI confirmation is required.

No fixed application-level polynomial degree, coefficient size,
root count or precision ceiling is imposed. Exact Euclidean
division, coefficient growth and finite computational resources
are still costs. The decision procedure is complete only for
the specified parameter-free univariate rational formula fragment.
Multivariate projection/lifting, free parameters, quantified
alternation, general algebraic-number arithmetic and PDE
integration remain outstanding. No Millennium Prize solution
is claimed.
