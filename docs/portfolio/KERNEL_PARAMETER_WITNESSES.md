# Proof-producing multivariate implications and polynomial witness elimination

This milestone complements KERNEL_UNIVARIATE_QE.md and the computational
parameter CAD engine with a sufficient proof-producing fragment for
arbitrary finite-dimensional rational polynomial systems. It certifies
universal implications between DNF sign formulas and equivalences of
parameterized existential formulas to proposed quantifier-free guards.
It is not a complete multivariate quantifier-elimination algorithm.

## Refuting all counterexample branches

For a proposed implication A => B, both formulas are DNF lists of
conjunctions, with atoms [polynomial index, relation to zero].
A counterexample satisfies one clause of A and falsifies at least one
atom of each clause of B. Enumerate every combination of these choices.
An empty consequent has one empty selection; an empty consequent
clause has no counterexample selection.

Normalize negated comparisons exactly. A weak inequality is g >= 0
and an equality is h = 0. For strict positivity of g, introduce a
fresh real t and require g >= 0, t >= 0, g*t - 1 = 0.
For disequality g != 0 use the same equality with no sign restriction
on t. Strict negative signs use -g. These encodings have precisely the
original feasible projection: for the forward direction choose
t = 1/g; conversely the inverse equation excludes zero and the
weak inequality fixes the sign.

Each counterexample branch is now a basic closed semialgebraic system
over the original and auxiliary coordinates. The obligations iterator
returns its exact sparse rational polynomials. A supplied rational
preordering-plus-ideal certificate for target -1 refutes that branch.
Each certificate is bound to its exact constraints, not merely to a
claimed infeasibility status.

The search iterator dovetails the previous rational Gram hierarchy
across every branch and returns the complete ordered certificate list
only when all have been found. A finite unresolved prefix is not a
proof. The search may never terminate for a false implication or a
true implication lacking a certificate in this rational fragment.

## Generated kernel proof

For each refuted conjunction generate a local Lean proof:
derive each normalized sign from its literal hypothesis, instantiate
the fresh inverse variables, and independently prove their equations
and signs by ordered-field reasoning, field_simp and ring.
Embed the exact generated preordering theorem and instantiate it at
these coordinates. Its conclusion 0 <= -1 is contradictory.
The final propositional tauto step combines the refuted branches
into the original implication. All mathematical source is generated
from validated rational polynomial data; there is no user-supplied
Lean text. The goal uses the original multivariate polynomials.

## Parameterized polynomial witness equivalence

For free parameters x and an existential tuple y, propose a DNF
guard G(x) and a tuple of rational polynomial functions W_i(x)
for each guard clause i. Construct two families of obligations:

    forall x,y, Phi(x,y) => G(x)
    forall x, G_i(x) => Phi(x,W_i(x)).

The second family uses exact sparse polynomial composition to
construct each substituted formula. Each implication is proved via
the branch refutations above. The generated equivalence proof
extracts existential witnesses in the forward direction. In the
reverse direction it splits the guard into its clauses, constructs
the corresponding polynomial witness tuple, and uses kernel-checked
ring identities to relate the substituted expressions to the original
formula. Thus the exact target is

    forall x, (exists y, Phi(x,y)) <=> G(x).

This permits piecewise polynomial Skolem witnesses, and proves both
necessity and sufficiency of the parameter conditions. It cannot
represent every semialgebraic witness (for example, a square root
of an arbitrary nonnegative free parameter). Guards and witness
functions are proposed inputs, not automatically synthesized here.
The computational CAD engine can suggest guards, but such suggestions
do not acquire kernel assurance without a separate proof.

## Example

To prove x >= 0 and y >= 0 implies xy >= 0, create a multivariate
implication recipe with polynomials x, y, xy. Its one counterexample
branch adds -xy >= 0, t >= 0 and -xy*t-1 = 0. The identity

    -1 = x*y*t + (-x*y*t-1)

is a rational preordering certificate with one constant positive
Gram block multiplying the constraints x, y and t, and unit ideal
multiplier. In code:

```python
from remetheon.memory import kernel_parameter_witnesses as k
from mathos.research import semialgebraic_certificates as s

fs = [[{"powers":[1,0],"coefficient":"1"}],
      [{"powers":[0,1],"coefficient":"1"}],
      [{"powers":[1,1],"coefficient":"1"}]]
A = [[[0,">="],[1,">="]]]
B = [[[2,">="]]]
o, = k.obligations(2,fs,A,B)
c = s.certificate(o["dimension"],o["inequalities"],o["equalities"],
                  o["target"],
                  [{"constraints":[0,1,3],"monomials":[[0,0,0]],
                    "gram":[[1]]}],
                  [[{"powers":[0,0,0],"coefficient":"1"}]])
recipe = {"mode":"implication","dimension":2,"polynomials":fs,
          "antecedent":A,"consequent":B,"certificates":[c]}
graph, generated_proof = k.translate(recipe)
```

For witness equivalence, witness_obligations returns the forward
problem and one reverse problem per guard clause; each is an input
to obligations or search. The corresponding certificate lists
form the forward and backward fields of the witness_equivalence
recipe. See tests/test_kernel_parameter_witnesses.py for the full
example of exists y, y=x+1 and x>=0 iff x>=0.

The reviewed polynomial_witness theorem-memory recipe replays the
exact graph binding, all polynomial data and generated proof through
the pinned Mathlib backend. Portable export/import preserves this
recipe. Only actual successful kernel replay permits admission;
translation alone is not evidence of a theorem.

## Verification and limitations

Four ordinary regressions cover multivariate multiplication,
strict signs, polynomial parameter witnesses, Boolean boundary
cases, tampering and deferred admission. One actual-kernel test
covers three generated examples and portable replay. An independent
CI job runs these tests before and after pinned Mathlib setup.

```sh
python -m unittest discover -s tests -p 'test_kernel_parameter_witnesses.py' -v
MATHOS_MATHLIB_ROOT=/trusted/mathlib4 python -m unittest discover -s tests -p 'test_kernel_parameter_witnesses.py' -v
```

New CI remains unconfirmed; generated Lean proof success has not yet
been established. No fixed application-level coordinate dimension,
degree, branch count or search height ceiling is imposed. Boolean
expansion, rational certificate discovery, generated proof size,
kernel elaboration and finite resources remain costs. This route
does not formally establish general CAD projection and lifting,
arbitrary algebraic Skolem functions, alternating quantifier
elimination, or continuum PDE regularity. No Millennium Prize
solution is claimed.
