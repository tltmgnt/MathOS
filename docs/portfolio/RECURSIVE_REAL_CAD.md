# Recursive real algebraic decomposition

This milestone extends BIVARIATE_CAD.md to arbitrary finite ordered
lists of real variables and existential or universal quantifiers.
It uses a more conservative rank-based projection rule, specifically
to handle nullification on positive-dimensional base cells.
It decides closed rational polynomial sentences in DNF, not yet
quantifier-free output formulas with free parameters.

## Projection: coefficients and rank indicators

Write an input polynomial f as a polynomial in the last variable y
with coefficients in the preceding rational polynomial ring. Include
all nonconstant coefficients in the projection. Their signs determine
whether f vanishes identically in y and, otherwise, its specialized
degree. Normalize nonzero projection factors by rational constants
and deduplicate them.

For each possible nonzero leading degree d>=2, use the corresponding
truncation F and its derivative F'. Construct the d-by-d symmetric
Bezout matrix with entries given by the coefficients of

    (F(y) F'(z) - F(z) F'(y))/(y-z).

At a real specialization of degree d its rank is
d-deg gcd(F,F'), the number of distinct complex roots of F.
This is the classical Bezout matrix rank theorem. Degree one has
one distinct root, and nonzero degree zero has none. For a real
symmetric matrix the rank is the largest index k for which the
coefficient of t^(d-k) of its characteristic polynomial is nonzero:
the eigenvalues are real, and the coefficient at the rank is the
signed product of all nonzero eigenvalues. All later coefficients
vanish. It is not necessary that all earlier coefficients be nonzero.

The projection includes every nonconstant characteristic coefficient,
computed by Faddeev-LeVerrier over the rational polynomial ring.
The implementation checks the final zero matrix identity. No
specialization-dependent division occurs in this projection; the
only divisions in the matrix recurrence are by positive integers.
This gives constant rank on every connected sign-invariant base cell.

In addition to each input polynomial, apply the same coefficient
and rank projection to every pair product of potentially nonconstant
polynomials in y. This tracks collisions of distinct input root sets.
A polynomial independent of y has no roots unless it nullifies, so
its coefficients suffice. The pair product of two nonnullified
polynomials has the union of their root sets. Truncations cover all
possible degree drops, even on positive-dimensional base cells.

## Why this gives sign-invariant lifting

On a connected sign-invariant base cell, the degree and distinct
complex-root count of each nonnullified polynomial are constant.
Locally about a base point, continuity of the roots of a fixed-degree
polynomial as a multiset places the nearby roots in disjoint small
disks around its distinct roots, with the same multiplicity totals.
Every disk has a root. The fixed distinct-root count implies exactly
one distinct root in each disk. Thus no root can split or collide
locally, multiplicities are locally constant, and the root in each
disk depends continuously on the base point. For real coefficients
conjugation preserves the root multiset; a disk centered at a real
root can be chosen symmetric about the real axis, so its single
distinct root stays real. Nonreal disks stay away from that axis.

Apply the same argument to each nonnullified pair product. It
prevents a common root of two polynomials from separating and
prevents distinct roots from meeting. Therefore the ordered union
of distinct real roots consists of continuous sections, with
constant membership in the original polynomials, over the base
cell. This produces connected sections and sectors: sections are
homeomorphic to the base; sectors are homeomorphic to its product
with an open interval by continuous interpolation (with the
unbounded cases handled by translation or the whole real line).
Nullified polynomials have sign zero throughout every fiber over
that base cell. Nonnullified ones have constant signs on the
connected sections and sectors, since their zero membership is
fixed. This establishes the inductive sign-invariance argument
without assuming that a projected polynomial cannot nullify
on a cell of positive dimension.

These classical rank and root-continuity arguments are documented
dependencies, not end-to-end Lean proofs of CAD.

## Nested algebraic sample fields

Each projected level is lifted at a sample of its parent cell.
Rational sectors use rational samples. At a root section, represent
a new algebraic element by a squarefree polynomial over the prior
ordered coefficient field and an isolating rational interval
containing exactly one root.

Elements are rational functions of the chosen root, with
coefficients in earlier extensions. Reduction modulo the defining
polynomial, GCD normalization and exact zero tests preserve field
operations at the selected root. The defining polynomial need
not be irreducible; a denominator is allowed only when nonzero
at the selected root, not merely when its remainder is nonzero.

For signs, first check whether gcd(P,f) has a root in the selected
interval, where P defines the algebraic root. If yes, f is zero
there. Otherwise isolate away all roots of f from that interval
by repeatedly shrinking the interval around the selected root.
Its sign is then the sign at a rational endpoint. Each test uses
Sturm arithmetic over the prior coefficient field, recursively.
Nonzero values have positive separation from the finitely many
other roots. This gives exact ordered coefficient arithmetic
without approximating algebraic coefficients. Constant values
are returned in the earlier coefficient field where possible.

The lifting engine reuses the exact Cauchy-bound doubling,
Sturm interval isolation and sign-cell machinery of the
bivariate implementation. It specializes the original polynomial
list at each level; degrees and nullification are recomputed
from scratch. The full tree of samples is represented by a flat
table of stacks indexed by paths of cell indices. Projection,
tree construction and bottom-up truth propagation are iterative.
Nested field arithmetic still uses ordinary Python calls, so
interpreter stack capacity is among the finite resource costs.

## Arbitrary finite quantifier sequences

```python
from mathos.research import recursive_real_cad as c
# forall x exists y forall z: y=x and z^2>=0
fs = [[{"powers":[0,1,0],"coefficient":"1"},
       {"powers":[1,0,0],"coefficient":"-1"}],
      [{"powers":[0,0,2],"coefficient":"1"}]]
formula = [[[0,"="],[1,">="]]]
q = ["forall","exists","forall"]
w = c.decide(fs,formula,q,4)
assert w["truth"]
assert c.verify(fs,formula,q,4,w)
```

The outermost variable is first. The number of variables is
determined by the nonempty quantifier list; there is no fixed
dimension or alternation ceiling in the algorithm. The DNF
format is the same as the earlier univariate engine. At the
leaf stacks evaluate the formula from the exact signs. At
each higher stack evaluate the corresponding quantifier on
its child truth values. The inductive sign-invariance argument
ensures that these are valid for every point in the parent
cell, not just its sample. The result is the truth of the
closed sentence.

For true existential sentences the nested true-cell choices
give rational or algebraic witnesses. For alternating formulas
the full stack truth table represents the quantified decisions;
a single numeric tuple does not certify a universally dependent
choice. This is a decision procedure, not explicit synthesis
of Skolem functions.

The verifier reconstructs all projection levels, validates
the supplied root intervals and their counts at every stack,
reconstructs signs and checks the bottom-up quantifier evaluation.
It rejects missing, duplicate or extra stack paths. It does not
need to rerun the initial interval-isolation search, although
algebraic coefficient sign tests may refine intervals internally.

## General semialgebraic implication adapter

nonnegative_on_set(n,g,h,f,bits) decides whether the conjunction
g_i>=0, h_j=0, f<0 has a solution in n real variables, by using
an existential quantifier for every coordinate. The result is
either counterexample or nonnegative_on_set. A successful proof
of nonnegativity includes vacuous truth on an empty set.
verify_nonnegative replays its complete CAD certificate. This
is a standalone route for the earlier semialgebraic constraints;
it does not automatically generate PDE regularity certificates
or replace existing SOS search scheduling.

## Assurance and limitations

```sh
python -m unittest discover -s tests -p 'test_recursive_real_cad.py' -v
# From the pinned Mathlib checkout:
lake env lean /path/to/MathOS/formal/RecursiveRealCAD.lean
```

Seven regression cases cover three-variable alternation,
nested irrational witnesses and field arithmetic, nullification
on a positive-dimensional cell, repeated roots and degree drops,
semialgebraic implication, a 24-quantifier constant formula,
large rational coefficients and replay tampering. Six scoped
Lean contracts cover product nonvanishing, a two-by-two rank
identity, interval ordering and cellwise quantifier logic.
The projection rank theorem, root continuity, recursive
ordered-field arithmetic, Sturm counts and full CAD correctness
are not yet kernel refined. New CI must confirm execution.

No fixed application-level dimension, degree, quantifier length,
root count or precision ceiling is imposed. The projection can
grow dramatically, and the cell tree, matrix arithmetic,
coefficient bit lengths, interpreter stack, time and memory
are real finite-resource constraints. This intentionally
conservative CAD is not a claim of practical efficiency on
arbitrary high-dimensional formulas. Free-parameter formula
extraction, general first-order expression parsing, persistent
partial CAD checkpoints and automated PDE integration remain
outstanding. No Millennium Prize solution is claimed.
