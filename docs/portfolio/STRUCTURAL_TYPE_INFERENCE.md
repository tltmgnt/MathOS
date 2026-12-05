# Structural type inference (R12)

This opt-in layer proposes types of existing closed UMIR expressions.
It does not change graph identity, trusted constants, kernel admission,
or the type system of Lean. Its reviewed fragment covers Nat, Int, Bool,
Prop, profile-available Unit/Rat/Real/Complex type names, simple function
types and List/Option/Prod/Sum applications. Supported value signatures
include natural/integer arithmetic, Boolean literals, id, List.nil,
List.cons and Prod.mk. Polymorphic signatures instantiate fresh
metavariables at each rendered occurrence. Explicit ascriptions and
expected closed simple types constrain inference. Scoped lambdas and
propositional quantifiers use annotated closed simple domains; equality
requires matching operand types. Logical connectives require Prop.

The arena represents types as flat DAGs. Unification follows variable
bindings, checks for circular types, and emits a resolved or partially
resolved type graph. Scope lookup respects binder shadowing. The
inference algorithm does not synthesize coercions, dependent types,
typeclass instances, arbitrary implicit arguments, definitional equality,
higher universes or overloaded arithmetic signatures. Even a valid Lean
expression can be outside this fragment. Fragment conflicts do not
establish invalidity in Lean.

```python
from remetheon.memory.structural_type_inference import infer
term={"nodes":[{"op":"const","name":"id"},{"op":"nat","value":4},
               {"op":"app","fn":0,"args":[1]}],"root":2}
print(infer(term,work_cap=1000))
```

The result distinguishes inferred, ambiguous, unsupported, fragment_conflict,
invalid and deferred states. An inferred type is only a structural proposal.
Ambiguous internal variables are counted even when the root type is known.
The optional expected parameter is a closed UMIR type expression, not a
raw Lean string.

specialize_typed(memory,target,source,profile=...,work_cap=...,check_cap=...)
uses the existing structural schema matcher to propose closed argument
graphs, screens each against its explicit simple binder domain, then calls
the native theorem specialization and fresh replay path. Source dependencies
and quarantine remain in force. It does not infer a dependent binder
domain or establish a new universally quantified theorem from examples.
The filter is intentionally incomplete: use the existing Lean path for
unsupported arguments. Only a proved result carries a freshly replayed
native proof identity.

The caller grants renewable instrumented work and checker allowances.
No fixed application-level mathematical depth or node ceiling is added.
Graph validation/rendering and arbitrary precision or memory costs are
not fully metered; the algorithm may consume substantial resources.
This is not a formally refined type checker.

Regression tests:
```sh
python -m unittest discover -s tests -p 'test_structural_type_inference.py' -v
```
Standalone tests use simulated checker controls and exercise the structural
inference independently. The pinned Lean workflow additionally checks
actual typed specialization. No general dependent inference or actual
verification success is asserted before CI. R12 remains partial.
