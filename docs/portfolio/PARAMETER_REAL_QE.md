# Symbolic parameter elimination and quantified strategies

This milestone extends RECURSIVE_REAL_CAD.md from closed quantified
sentences to formulas with a nonempty initial segment of free real
parameters followed by a nonempty quantified suffix. It extracts a
quantifier-free rational polynomial DNF, identifies parameter regions,
and records cell-index strategies for the quantified game.

## Why derivative-closed projection is needed

The sign vector of an ordinary projection set need not uniquely
identify a connected component. For example the two outer sectors
of x^2-1 have the same sign for that polynomial. Simply taking
the disjunction of successful sample sign vectors could incorrectly
include a disconnected region. The new opt-in projection includes
every nonzero derivative in the last coordinate of every polynomial
at each free-coordinate level, before projecting further. The original
closed-sentence algorithm and its version-one certificates are unchanged.

Fix the preceding coordinates in a parameter cell. For any univariate
real polynomial f, a specified simultaneous sign condition on f and
all of its derivatives describes an interval, a singleton, or the
empty set. This follows inductively: the sign conditions on f' and its
derivatives define an interval; f is monotone or constant on that
interval, and restricting its sign preserves order convexity.
Intersecting these intervals over all fiber polynomials again gives
an interval or the empty set. Hence two distinct fiber cells cannot
have the same full derivative sign vector: if they did, the entire
segment between them would have that sign vector, contradicting the
intervening root or sector of a nonnullified polynomial.

The recursive CAD rank projection and lifting arguments guarantee
that signs and root-section ordering hold uniformly over each parent
cell, including nullification and degree drops. At each successive
free level the derivative-closed sign vector identifies exactly
one child of the previously described parent. The conjunction of
these vectors therefore describes exactly the whole parameter cell.
The extractor checks that no two complete sample signatures collide.
The mathematical argument is documented; neither the full derivative
sign theorem nor the recursive CAD soundness theorem is kernel refined.

## Extracting an explicit quantifier-free formula

Input polynomial exponents have length free_dimension + len(quantifiers),
with the free coordinates first. The output polynomials have exactly
free_dimension exponents. Earlier projection polynomials are padded
with zero exponents and exact duplicates are removed. Each parameter
region is represented by a conjunction of signs of these polynomials.
Keep the disjunction of all regions whose quantified suffix is true.
The result is an ordinary rational polynomial DNF, with no root-index
predicates, sample coordinates, or quantifiers in the formula itself.

```python
from mathos.research import parameter_real_qe as qe

# Free parameter x, proposition exists y: y^2=x
fs = [[{"powers":[0,2],"coefficient":"1"},
       {"powers":[1,0],"coefficient":"-1"}]]
phi = [[[0,"="]]]
q = ["exists"]
c = qe.eliminate(fs,phi,1,q,4)
assert qe.verify(fs,phi,1,q,4,c)
assert qe.evaluate(c,[2])["truth"]
assert not qe.evaluate(c,[-1])["truth"]
```

The extracted formula is equivalent to x>=0, though the raw DNF
may use redundant clauses and auxiliary polynomials rather than this
minimal presentation. The complete region table includes false cells
as well as true ones. Constants and empty formulas retain their usual
Boolean meanings.

Internally the free prefix is assigned existential placeholders solely
to reuse the full CAD tree constructor. The tree root truth indicates
that some parameter satisfies the suffix. It is NOT a universal
parameter guarantee. The extracted truth at each free leaf is the
suffix truth; no dummy-prefix aggregation is used to label those
regions. The opt-in CAD evidence uses a distinct derivative version.

## Constructive strategy representation

For each quantified stack with a true existential or false universal
truth value, retain the first child with that truth value. For a
true universal or false existential stack, retain all children.
These are the choices of the winning player or counterplayer in the
cell game. The choice specifies an ordered root section or intervening
sector at that stack, not an absolute numerical witness that works
throughout the entire region. A cell selector is a symbolic strategy
descriptor: to realize a sector at a particular parent point, one
must construct a point between its actual specialized neighboring
roots. A root choice denotes the corresponding actual root.

instantiate replays the parameter certificate and substitutes an exact
rational parameter tuple into the original polynomials. It constructs
a fresh closed CAD for the specialized suffix, checks agreement with
the extracted DNF, and returns its exact rational or algebraic sample
and strategy table. The specialized sample choices are not stale
samples from the generic parameter cell. For alternating quantifiers,
choices are dependent on the prior cell path; a single tuple is not
a proof of a universal statement.

```python
w = qe.instantiate(fs,phi,1,q,4,c,[2])
assert qe.verify_instance(fs,phi,1,q,4,c,[2],w)
# Follow the first selected cell in the specialized stack:
i = w["strategies"][0]["children"][0]
root = w["cad"]["stacks"][0]["cells"][i]
assert root["kind"] == "root"
```

This returns an exact root representation for a witness to y^2=2.
The evaluator accepts rational parameters only; the output polynomial
formula has meaning over all real parameters, including irrational
ones. General algebraic parameter input, a symbolic evaluator of
dependent root/sector selection functions and explicit simplified
Skolem expressions remain future work.

## Replay and assurance

The verifier reconstructs derivative-closed projection and verifies
the supplied root covers, sign tables and quantified truth values.
It regenerates the parameter DNF, complete region list and cell
strategies. Instance verification replays the specialized CAD instead
of rerunning its isolation search. evaluate alone assumes that the
certificate was already trusted; use verify first for untrusted data.

The predecessor #441 initially failed four Python regression tests
because coercion and negation constructed values with a value object
instead of the owning field. The predecessor fix also explicitly
dispatches mixed-depth arithmetic and handles rational comparison
results. The new branch is based on that corrected commit. CI must
confirm the fix and this milestone.

```sh
python -m unittest discover -s tests -p 'test_parameter_real_qe.py' -v
# In the pinned Mathlib checkout:
lake env lean /path/to/MathOS/formal/ParameterRealQE.lean
```

Six regression cases cover one- and two-coordinate parameter regions,
disconnected sign sectors, irrational specialized witnesses, alternating
quantifier counterstrategies, a 24-coordinate constant region, legacy
replay and tampering. Six scoped Lean contracts cover monotone sign
comparison, abstract region equivalence and quantified choice logic.
The full CAD soundness and derivative-sign argument are classical
dependencies, not complete kernel refinements.

There is no fixed application-level dimension, quantifier count,
polynomial degree or precision ceiling. Extra derivative projection
can greatly increase the number of cells, and finite resources remain
real constraints. Output DNF minimization, persistent partial CAD
checkpoints, automatic theorem-memory admission, and PDE integration
are not included. No Millennium Prize solution is claimed.
