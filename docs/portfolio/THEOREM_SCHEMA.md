# Quantified theorem schemas and structural abstraction

This opt-in extension of #364 introduces alpha-aware structural matching,
closed explicit argument inference for leading universal quantifiers, and
dependency-bound specialization of stored theorem proofs. The recursive
agenda tries these schema routes before ordinary closed logical expansion.

Matching respects nested binder scope, refuses inferred arguments that
depend on a target-local binder, and requires consistent repeated parameter
matches. It does not solve higher-order unification or infer missing
parameters. The kernel checks the exact instantiated conclusion and the
types of every argument. Tactic-only recipes remain nonexportable.

## Generalizing examples

```python
from remetheon.memory.theorem_memory import TheoremMemory
from remetheon.memory.theorem_schema import (
    generalize_pair, verify_generalization, specialize_matching,
)

def eq(n):
    return {"nodes": [
        {"op": "nat", "value": n},
        {"op": "eq", "left": 0, "right": 0},
    ], "root": 1}

nat = {"nodes": [{"op": "const", "name": "Nat"}], "root": 0}
memory = TheoremMemory("research.sqlite")
try:
    candidate = generalize_pair(eq(2), eq(7), nat)
    print(candidate["status"])  # conjecture, not an established theorem
    print(verify_generalization(memory, candidate))
    print(specialize_matching(memory, eq(9001)))
finally:
    memory.close()
```

Anti-unification preserves shared structure and introduces one universal
parameter per distinct disagreement pair, including repeated occurrences
represented by different DAG indices. The caller proposes the parameter
domain. Inputs must be binder-free closed expressions. The result is a
conjecture regardless of the validity of its instances. A fresh proof
is mandatory. The default attempts an explicit lambda/reflexivity proof for
equality schemata; other goals can use a reviewed tactic or explicit proof
term. A successful explicit proof becomes available to subsequent schema
specialization, with the parent theorem tracked as a dependency.

## Verification

```sh
python -m unittest discover -s tests -p 'test_theorem_schema.py' -v
MATHOS_TEST_LEAN=1 python -m unittest discover -s tests -p 'test_theorem_schema.py' -v
```

Tests include alpha-renaming, nested binder capture rejection, repeated
holes, 1,500-node traversal, deferred outcomes, transitive quarantine,
actual Lean specialization, type mismatch rejection and rejection of
an invalid generalization. Separate storage-only tests mock replay;
the actual kernel tests are not mocked. CI must confirm execution.

## Boundaries

No fixed application-level schema count, graph depth or parameter count
is introduced. The matcher is syntactic and first-order, not a type
inference or definitional equality engine. The parameter domain is shared
and supplied by the caller, rather than discovered; anti-unification does
not yet abstract binders or invent domain bridges. The schema index filters
by profile and outer forall, and may still scan all matching schemas.
Substitutions and generated proof terms can consume substantial resources.
The implementation supports pinned Init and Mathlib profiles through
the existing memory backend; cross-profile transfer remains unsupported.
No claim of mathematical novelty, autonomous invariant discovery or
Millennium Prize progress follows from these illustrative proofs.
