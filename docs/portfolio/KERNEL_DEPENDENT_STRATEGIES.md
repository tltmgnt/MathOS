# Dependent polynomial strategy synthesis and alternating quantified proofs

This milestone extends KERNEL_PARAMETER_WITNESSES.md from one
existential block to guarded, arbitrary finite alternating real
quantifier sequences. It generates both winning strategies and
counterstrategies with exact rational polynomial moves.

## Causal strategy representation

For free coordinates x and an ordered quantifier list Q, designate
the existential player as the winner when truth is true, or the
universal player as the winner when truth is false. A strategy
contains one polynomial for each winning move, with coordinates
consisting of x and only the preceding opponent moves, in order.
A separate tuple is provided for each DNF guard clause. Earlier
winning moves can be encoded by composing their polynomials.
The parser enforces the exact dimension for each move and rejects
references to future opponent coordinates. Empty polynomial lists
represent zero. No fixed quantifier length or degree is imposed.

For a positive strategy, substitute every winning move into the
original polynomial body by exact sparse composition. The terminal
proof obligation is the implication from the corresponding guard
clause to the substituted body, universally quantified over all
remaining opponent coordinates. For a negative strategy, require
the implication from guard AND the substituted original body to
False. This avoids relying on an unchecked transformation to a
dual formula.

The preceding multivariate implication engine generates rational
preordering refutation obligations for all failing DNF branches.
Every leaf certificate is bound to its exact algebraic constraints.

## Independent kernel proof generation

The translator constructs the original UMIR sentence

    forall x, Guard(x) -> Q_1 y_1 ... Q_n y_n, Phi(x,y)

or the corresponding negation of the quantified suffix. Local
terminal lemmas are generated via the reviewed polynomial implication
translator. For a true suffix, introduce each universal move and
construct each existential witness at the actual preceding arguments.
For a false suffix, assume the suffix and follow its quantifiers:
extract each existential opponent move and specialize each universal
quantifier at the chosen counterwitness. The terminal proof uses
kernel-checked ring identities for every polynomial substitution,
then applies the corresponding terminal lemma to prove the body
or derive False. Guard clauses are handled by explicit disjunction
elimination. All generated proof source derives from validated data;
there is no caller-supplied Lean code.

## Autonomous candidate synthesis

The candidate iterator first extracts polynomial assignments from
explicit equality atoms whenever the winning variable has a nonzero
constant coefficient and all other variables are available preceding
opponent coordinates. It also proposes zero and coordinate projections.
For other cases it enumerates finite rational polynomial tables by
increasing degree, integer numerator height and common denominator
height. Every finite rational polynomial tuple occurs at finite
height, although this exhaustive enumeration can be very expensive.

discover adds one candidate at each stage and advances every active
candidate's terminal certificate searches. A difficult earlier
candidate cannot permanently block a later one as long as individual
finite operations terminate. The previous branch solver in turn
dovetails rational Gram template degrees and coefficients. Completed
guard proofs are retained while other guard clauses are searched.
The final recipe is yielded only after every terminal implication
has all required infeasibility certificates and translation succeeds.
It is a proof candidate, not yet a kernel theorem. False conjectures
or conjectures without polynomial strategies or rational certificates
may leave the search unresolved indefinitely.

```python
from remetheon.memory import kernel_dependent_strategies as d
from remetheon.memory.theorem_memory import TheoremMemory

# forall x exists y: y=x
fs = [[{"powers":[0,1],"coefficient":"1"},
       {"powers":[1,0],"coefficient":"-1"}]]
data = dict(free=0, quantifiers=["forall","exists"],
            polynomials=fs, formula=[[[0,"="]]],
            guards=[], guard_formula=[[]], truth=True)
for event in d.discover(**data):
    if event["status"] == "recipe_found":
        recipe = event["recipe"]
        break
# The caller still requires a pinned kernel:
memory = TheoremMemory("theorems.sqlite", mathlib_root="/trusted/mathlib4")
rid = d.admit(memory,recipe)
assert memory.replay(rid)["evidence"]["status"] == "kernel_checked"
memory.close()
```

The dependent_strategy recipe binds the exact generated proposition
and uses pinned Mathlib, transitive axiom auditing and existing
portable theorem replay. Neither a candidate nor a domain certificate
alone can be admitted as a theorem.

## Assurance and limitations

Five ordinary regression methods cover automatic equation-derived
witness hints, four alternating quantifiers, counterstrategies,
piecewise parameter guards, causal dependency rejection, a finite
prefix of fair search, a 24-quantifier constant formula, tampering
and deferred admission. One actual-kernel integration method checks
positive and negative strategy examples and portable replay.
An independent CI job runs the tests before and after pinned
Mathlib setup. New CI remains unconfirmed.

```sh
python -m unittest discover -s tests -p 'test_kernel_dependent_strategies.py' -v
MATHOS_MATHLIB_ROOT=/trusted/mathlib4 python -m unittest discover -s tests -p 'test_kernel_dependent_strategies.py' -v
```

This is automatic synthesis in the rational polynomial witness
fragment. It does not synthesize arbitrary algebraic root functions,
automatically discover guards, formally establish general CAD
projection/lifting, or persist the in-memory strategy search
frontier. It depends on the earlier rational preordering proof
translation and its pending kernel integration tests. Finite
arithmetic, search complexity, memory and kernel elaboration
remain real constraints. No Millennium Prize solution is claimed.
