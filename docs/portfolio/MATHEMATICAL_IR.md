# Typed mathematical knowledge representation

This opt-in layer continues higher-order abstraction (#355). It provides
immutable typed views of canonical statements in the existing checker
registry: finite XOR entailment, Boolean CNF decisions (RUP/SAT), Hall
guard unsatisfiability, and registered Lean propositions. Parsing identifies
the type and checks its shape; only replay certifies a statement. Lean
declarations remain opaque and must use the pinned registered checker.
No stored Lean code is executed and no textual equivalence is inferred.

## Certified finite algebra to SAT transformation

For a bounded XOR problem, construct a CNF for its original axioms
conjoined with the negated conclusion. Assign DIMACS variables by sorted
variable names and block every parity-violating assignment to each equation.
Constant equations are supported. The CNF holds on precisely the
assignments satisfying all axioms and falsifying the goal.

For an entailment, replay the XOR certificate with an actual consistency
witness. For inconsistent axioms, replay the separate contradiction
certificate. Both cases translate to UNSAT, but they remain distinct
source statuses. For a countermodel, check the source assignment and
translate it into a SAT model. For UNSAT, generate a full binary tree of
blocking clauses in postorder and check each RUP addition with the existing
solver-independent checker. This is an intentionally exponential bounded
construction, not an efficient general parity-to-SAT solver.

verify_translation reconstructs the deterministic encoding, checks the
variable map, replays source evidence, checks target decision and
certificate, and binds optional record IDs to their statements. It
verifies mathematical evidence, not the availability or authenticity of
historical storage metadata.

## Typed knowledge graph

Read-only projection of up to 64 verified records with source checker,
type and provenance edges. Cross-type edges are explicitly marked when
both endpoints are in the projection. Edges are provenance, not
logical equivalences. Unavailable records are reported separately.

Optional target admission uses the existing immutable Knowledge store.
If an exact available XOR record is supplied or found, its ID becomes
the requested provenance dependency. If the target already exists with
different provenance, it is not rewritten and dependency_recorded is
false when the requested edge is absent. A quarantined explicit source
is rejected; dependent reads fail closed under the existing lifecycle.
Without an available source record the independently verified CNF may
be admitted without a cross-type dependency.

```python
from remetheon.memory.mathematical_ir import (
    MathematicalObject, bridge_xor_cnf, verify_translation, knowledge_graph,
)

source = knowledge.prove_xor(problem)["lemma_id"]
bridge = bridge_xor_cnf(knowledge, problem, source_id=source, persist=True)
assert verify_translation(knowledge.registry, bridge)
graph = knowledge_graph(knowledge)
```

```sh
python -m unittest discover -s tests -p 'test_mathematical_ir.py' -v
python -m remetheon.memory.mathematical_ir_benchmark --output artifacts/discovery/mathematical-ir.json
```

Seven test methods (one requires pinned Lean) and seven designed cases
cover typed checker adapters, source status distinctions, assignment-level
encoding equivalence, tamper rejection, provenance, quarantine, resource
limits and immutable existing records. The benchmark checks an independent
truth-table oracle, both certificates and all assignments in each case.

Limits: at most six variables for the explicit XOR-to-CNF bridge, 32
original XOR axioms, and the existing checker budgets. No general
cross-domain proof synthesis, Lean-to-SAT translation, automatic
cross-domain correspondence discovery, physical knowledge compression,
runtime improvement, independent research holdout or P versus NP claim.
