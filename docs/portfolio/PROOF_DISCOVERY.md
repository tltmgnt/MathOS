# Recursive proof decomposition and lemma discovery

This layer connects UMIR to indexed theorem memory (#363) with a durable
proof-obligation agenda. It automatically creates smaller closed goals for
conjunctions, disjunctions and biconditionals, generates explicit proofs for
True, syntactically reflexive equality and identity implications, and looks
for stored implication theorems whose consequent matches the target's
rendered expression. Implication premises become new proof obligations.
Disjunction alternatives compete; unresolved branches do not establish
falsity. A successful construction or application is rechecked in Lean
and stored with dependencies, rather than trusting the search plan.

## Example

```python
from remetheon.memory.theorem_memory import TheoremMemory
from remetheon.memory.proof_discovery import ProofDiscovery

goal = {"nodes": [
    {"op": "const", "name": "True"},
    {"op": "const", "name": "False"},
    {"op": "or", "left": 1, "right": 0},
    {"op": "and", "left": 0, "right": 2},
], "root": 3}
memory = TheoremMemory("research.sqlite")
try:
    plan = ProofDiscovery(memory, goal)
    for event in plan.run():
        print(event)
finally:
    memory.close()
```

Reopening the database with the same goal and profile resumes durable
expansion and route records. Call step() for one action or run() for
iteration until proved, deferred or unresolved. Stop between actions
without losing committed results. A root proof is replayed before reporting
proved. Call refresh() after new knowledge or quarantine to rebuild routes
and replay usable proofs. The same database stores the intermediate theorems.

## Verification

```sh
python -m unittest discover -s tests -p 'test_proof_discovery.py' -v
MATHOS_TEST_LEAN=1 python -m unittest discover -s tests -p 'test_proof_discovery.py' -v
```

Storage tests use simulated replay only to exercise scheduling, restart and
deferral. Separate kernel tests exercise real conjunction/disjunction
construction, stored-implication reuse, quarantine and cycle handling.
A 1,500-node extraction test checks iterative graph traversal, not a Lean
proof of that depth. Execution must be confirmed in CI.

## Scope and next work

No fixed goal-count or decomposition-depth ceiling is imposed. Search is
an incomplete set of closed logical rules and exact rendered consequent
matching, not general unification, quantified proof search, induction or
hypothesis synthesis. A cyclic route cannot establish its own premise.
Tactic-only proofs are not exportable yet. Goals are processed serially;
a deferred step pauses the run and kernel work is not checkpointed mid-call.
Fresh evidence is rechecked; quarantine cannot be overridden by the agenda.
The current route lookup and proof expansion can consume substantial
resources. Research planning tables are not authenticated, and the trusted
single-writer theorem-memory model remains in force.

Future work includes binder-aware schema instantiation, structural
generalization, contextual hypothesis management, adaptive proof-strategy
ranking, scalable proof-term export and distributed scheduling. This is
a research infrastructure milestone, not a mathematical novelty or
Millennium Prize proof.
