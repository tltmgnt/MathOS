# Hierarchical mathematical theory discovery

Builds on the quantified schema and adaptive research layers (#365–366).
A durable theory frontier pairs previously verified theorem records and
caller-supplied candidate parameter domains. Scoped anti-unification
preserves shared binders, renames local variables consistently and
abstracts only closed disagreement subexpressions. New universally
quantified conjectures are checked independently of their examples.
Reviewed proof templates synthesize explicit equality-reflexivity and
identity-implication lambda terms. A verified schema can itself become an
example for a higher-level abstraction.

## Example: abstracting over types

```python
from remetheon.memory.theorem_memory import TheoremMemory
from remetheon.memory.theory_discovery import TheoryDiscovery, pattern_term

def family(name):
    return {"nodes": [
        {"op": "const", "name": name},
        {"op": "var", "binder": 0},
        {"op": "eq", "left": 1, "right": 1},
        {"op": "forall", "binder": 0, "domain": 0, "body": 2},
    ], "root": 3}

memory = TheoremMemory("theory.sqlite")
try:
    theory = TheoryDiscovery(memory, "type reflexivity")
    for name in ("Nat", "Int"):
        goal = family(name)
        proof = memory.admit(goal, {"kind": "term", "term": pattern_term(goal)})
        theory.add(proof)
    theory.add_domain({"nodes": [{"op": "type", "level": 0}], "root": 0})
    for event in theory.run(work_budget=1):
        print(event)
    print(list(theory.edges()))
finally:
    memory.close()
```

This proposes the theorem forall T : Type, forall x : T, x = x.
The examples do not establish its truth. The new proof is replayed
in Lean, then specialized back to both exact source statements.
A hierarchy edge exists only when both the schema and its instance
witness replay. The source records are provenance, not logical premises
of the generalized theorem. Partial specialization can retain an inner
forall telescope, enabling reuse at multiple abstraction levels.

## Durable exploration

The database retains registered theorem members, candidate domains,
attempts and witnessed hierarchy edges across restarts. New successful
schemas join the same frontier. Step processes one pair/domain; run
accepts an optional caller-defined action budget. Deferred pairs can
be retried explicitly. No fixed count of members, attempts, abstraction
levels or graph nodes is introduced. Exhausted candidates are not
refutations; unavailable verification does not establish falsity.

## Verification and limits

```sh
python -m unittest discover -s tests -p 'test_theory_discovery.py' -v
MATHOS_TEST_LEAN=1 python -m unittest discover -s tests -p 'test_theory_discovery.py' -v
```

Scheduling tests use a simulated checker; separate Lean tests exercise
actual two-level generalization, type specialization, proposition identity,
scope rejection and quarantine. CI must confirm execution.

The initial engine is a structural abstraction hierarchy, not arbitrary
mathematical theory synthesis. Parameter domains are supplied by the
caller, disagreement subterms must be closed, and proof templates are
reviewed rather than dynamically invented. It does not infer new axioms,
general higher-order unification, invariants, or mathematical equivalences
between unrelated domains. The pair frontier may grow combinatorially;
attempt lookup scans candidate pairs. Work is serial, and kernel calls
are not checkpointed internally. The existing trusted backend and
single-writer assumptions remain. No independent mathematical novelty,
performance improvement, or Millennium Prize result is claimed.
