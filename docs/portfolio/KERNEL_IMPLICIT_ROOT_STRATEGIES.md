# Implicit algebraic root strategies

Extends KERNEL_DEPENDENT_STRATEGIES.md beyond polynomial witness
functions to square roots and general bracketed polynomial roots.
The exact theorem remains a guarded alternating real sentence (or
its negation), with no unverified assumptions about root selection.

## Causal move descriptors

For a winning move after n previous real coordinates, including
parameters and earlier selected roots, use one of:

* polynomial: value is a rational polynomial in those n coordinates;
* sqrt: radicand is a rational polynomial in those coordinates;
* root: polynomial is a rational polynomial in n+1 coordinates,
  and lower and upper are rational polynomials in n coordinates.

For a square root, require f>=0 before choosing y=sqrt(f), then
record y>=0 and y^2=f. For a general oriented polynomial equation
F(x,y)=0, require L(x)<=R(x), F(x,L(x))<=0 and F(x,R(x))>=0.
The intermediate value theorem gives a root in the closed interval.
Reversing the polynomial sign handles the opposite orientation.
Equal endpoints are allowed if they already give a root.
Record y-L>=0, R-y>=0 and F(x,y)=0. Polynomial moves record y=W(x).

The exact dimensions reject dependencies on future coordinates.
Previously chosen algebraic values can appear in later move
descriptors. For the general root relation we do not assume
uniqueness: all later totality and terminal obligations must hold
for every choice satisfying the graph constraints. This is a
relational Skolem strategy, not a canonical algebraic-number
representation or an executable numerical root selector.

## Totality and terminal proof obligations

For every guard clause and winning move, prove the required
conditions from the guard and all earlier graph constraints,
universally over all previous coordinates. Opponent moves are
unrestricted real variables. A terminal proof then establishes
the original DNF for a positive strategy, or refutes it for a
negative strategy, from all accumulated graph constraints.

Each implication uses the earlier multivariate rational preordering
translator. The generated Lean proof independently constructs the
actual winning moves using polynomial expressions, Real.sq_sqrt
and Real.sqrt_nonneg, or polynomial continuity and the intermediate
value theorem. Ring identities relate normalized constraints to
their actual expressions. In a positive game, construct existential
witnesses and introduce universal arguments; in a negative game,
assume the original quantified statement, extract its existential
moves and specialize its universal moves at the constructed
counterwitnesses. No raw caller Lean code is accepted.

For example, on the guard x>=0, the strategy for
exists y exists z, y^2=x and z^2=y is

    y = sqrt(x)
    z = sqrt(y)

The second move's nonnegative radicand follows from the first
move's graph constraints. This proves the existence of a fourth
root even when no rational polynomial in x can serve as a witness.
For exists y, y^3=2, choose the root equation y^3-2 with endpoints
1 and 2; the bracket conditions can be proved exactly. The
counterstrategy for forall y, y^2 != x under x>=0 uses sqrt(x).

## Automatic proposal and search

The candidate iterator recognizes linear and pure quadratic
equations involving the next winning coordinate and no future
coordinates, then proposes polynomial or square-root descriptors.
It also proposes oriented root equations with initial brackets.
After the finite hints, it streams arbitrary rational polynomial
move values, radicands, root equations and bracket endpoints by
increasing finite coefficient/degree height. The Cartesian product
is streamed without first materializing the entire height shell.
Every finite strategy of this descriptor grammar occurs at finite
height. The finite shells can nevertheless be extremely expensive.

discover interleaves candidates and their totality and terminal
certificate searches. A quick refutation recognizer handles
constant contradictions, exact equality divisibility and simple
inverse-sign products before falling back to the unbounded
rational Gram hierarchy. These finite heuristics do not limit the
subsequent search. A recipe is yielded only when every required
certificate is found and translation succeeds. Search may not
terminate on an unsupported or false conjecture.

propose_regions reuses the existing parameter CAD engine to extract
positive and negative guard DNFs. It independently replays the CAD
evidence and labels it domain_replayed_not_kernel. These are hints
to the synthesis engine, not automatically admitted mathematical
equivalences. A guarded result is certified only by its separate
implicit strategy proof. This milestone does not yet prove that
the proposed guards form a complete kernel-certified partition.

## Usage

```python
from remetheon.memory import kernel_implicit_root_strategies as r
from remetheon.memory.theorem_memory import TheoremMemory

data = dict(
    free=1, quantifiers=["exists","exists"],
    polynomials=[
        [{"powers":[0,2,0],"coefficient":"1"},
         {"powers":[1,0,0],"coefficient":"-1"}],
        [{"powers":[0,0,2],"coefficient":"1"},
         {"powers":[0,1,0],"coefficient":"-1"}]],
    formula=[[[0,"="],[1,"="]]],
    guards=[[{"powers":[1],"coefficient":"1"}]],
    guard_formula=[[[0,">="]]], truth=True)
for event in r.discover(**data):
    if event["status"]=="recipe_found":
        recipe=event["recipe"]
        break
memory=TheoremMemory("theorems.sqlite",mathlib_root="/trusted/mathlib4")
rid=r.admit(memory,recipe)
assert memory.replay(rid)["evidence"]["status"]=="kernel_checked"
memory.close()
```

The implicit_root_strategy recipe binds the original exact UMIR
proposition, regenerates all proofs, and requires pinned Mathlib
replay and transitive axiom auditing before portable theorem-memory
admission. A discovered recipe or a domain certificate alone
is not a theorem.

## Verification and limitations

Five ordinary regression methods cover nested square-root moves,
automatic synthesis, bracketed cubic roots, counterstrategies,
future-coordinate rejection, parameter region hints, exact binding,
tampering and deferred admission. One actual-kernel integration
method exercises all three root examples and portable replay.
The independent CI job tests the generation and pinned backend.

```sh
python -m unittest discover -s tests -p 'test_kernel_implicit_root_strategies.py' -v
MATHOS_MATHLIB_ROOT=/trusted/mathlib4 python -m unittest discover -s tests -p 'test_kernel_implicit_root_strategies.py' -v
```

New CI and actual generated proof replay remain unconfirmed.
No fixed application-level degree, quantifier count, parameter
dimension, bracket magnitude or coefficient height is imposed.
Finite arithmetic and proof resources remain real constraints.
General algebraic function graphs, automatic kernel-certified
parameter partitions, full CAD refinement, persistent synthesis
and continuum PDE proofs remain outstanding. No Millennium Prize
solution is claimed.
