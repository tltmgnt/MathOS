# General theorem foundation (UMIR v1)

This opt-in layer goes beyond finite Boolean goals: a flat expression DAG
can represent dependent binders, types, propositions, functions, application,
equality, quantifiers and logical connectives. A closed graph is rendered to
a Lean term. Lean 4.14.0, not Python, determines whether it is well typed and
whether a submitted proof inhabits the exact goal. An identity binds the graph
and rendered goal; it does not identify semantically equivalent statements.

## Example

```python
from remetheon.memory.general_theorem import check, search

goal = {"nodes": [
    {"op": "prop"},
    {"op": "var", "binder": 0},
    {"op": "arrow", "left": 1, "right": 1},
    {"op": "forall", "binder": 0, "domain": 0, "body": 2}
], "root": 3}
print(check(goal, strategy="assumption"))
for attempt in search(goal):
    print(attempt["status"])
```

The goal is the theorem that every proposition implies itself. Explicit
proof-term graphs are accepted as an alternative to a fixed tactic template.
Reference indices point backward, and unbound variables, cyclic references,
unexpected fields, unknown constants and raw source injection are rejected.

```sh
python -m unittest discover -s tests -p 'test_universal_ir.py' -v
MATHOS_TEST_LEAN=1 python -m unittest discover -s tests -p 'test_universal_ir.py' -v
```

The first command exercises structural checks; the second additionally uses
pinned Lean. Tests include quantified propositions, natural-number and
arbitrary-type identities, an existential goal, wrong proof rejection and a
1,500-node-deep graph (structural rendering only). No fixed graph-depth or
node-count ceiling is imposed. Actual Lean and machine resource constraints
remain. Search uses a small reviewed tactic catalog; failure is unresolved,
not refutation. Optional replay timeout returns deferred. Successful replay
reports the exact goal, source digest, toolchain and transitive axiom audit.
Only the trusted Lean Init environment and a reviewed constant vocabulary are
enabled; no arbitrary source or imports are accepted. An approved vocabulary
can be passed to the renderer, but the verifier still uses its pinned policy.

## Next work

The name UMIR describes the intended foundation, not complete mathematical
coverage. Mathlib and pinned external library profiles, verified dependency
reuse, indexed persistent theorem memory, recursive decomposition, generalized
proof graphs, specialized research engines and independent theorem discovery
evaluation are subsequent milestones. The code neither infers informal
statement fidelity nor establishes an open-problem proof. v1 and open research
v2 records remain unchanged. Execution and formal verification must be
confirmed in CI before merge.
