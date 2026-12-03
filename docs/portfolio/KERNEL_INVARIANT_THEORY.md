# Kernel algebraic invariant discovery

This laboratory mines reachable carrier and operation symbols from freshly
replayed theorem memory. The reviewed concrete carriers are Nat, Int and
Real; reviewed operations are addition, multiplication, minimum and maximum.
Occurrences are suggestions, not evidence that an operation has any law.
A mixed-domain source can propose a false or irrelevant pair.

## Structure formation

For each candidate pair, independently check associativity, commutativity,
idempotence, left/right cancellation, and (for addition or multiplication)
left/right unit laws for the distinguished zero or one. Each obligation is
an exact UMIR graph. A reviewed tactic recipe is regenerated from data and
checked in the pinned Mathlib environment. Failure is unresolved, not false.

A semigroup, commutative semigroup, band, semilattice operation, monoid or
commutative monoid profile is admitted as the conjunction of its independently
verified laws. These are evidence-bearing law bundles, not generated Lean
typeclass instances. A semilattice operation here means the equational
associative, commutative and idempotent operation, not a separately checked
order structure.

## Abstract invariant discovery

The grammar constructs genuine polymorphic-in-carrier propositions by
quantifying a carrier A : Type 0 and an explicit binary operation
op : A -> A -> A. No concrete theorem is promoted to a generic theorem.
For example, associativity and commutativity imply
op a (op b x) = op b (op a x). Associativity and idempotence imply
op a (op a x) = op a x. These identities express commuting and idempotent
left translations. The generated proof terms use transitivity, symmetry
and congruence and bind the exact abstract goal.

Every subset of the reviewed associativity/commutativity/idempotence
hypothesis vocabulary is also scheduled as a separate abstract obligation.
Canonical sufficient subsets have exact reviewed proof terms; other subsets
use independent tactic search. The sufficient_guards method returns
inclusion-minimal sets among successful, freshly replayed proofs only.
An unproved smaller set is not evidence of necessity. There is no claim
of globally weakest hypotheses.

For concrete transfer, separately verify the generic theorem, specialize
it at the selected carrier and operation, and apply the concrete law
proofs. All dependency records are regenerated and checked by Lean.
The abstract homomorphism theorem independently proves that a binary
operation-preserving map carries an idempotent element to an idempotent
element. It is a conditional theorem, not an automatic arbitrary map
discovery mechanism.

## Running and recovery

```python
from remetheon.memory.kernel_invariant_theory import InvariantLab

lab = InvariantLab("algebraic.sqlite", theorem_memory)
try:
    event = lab.step()  # scan one theorem or advance one proof task
    proof = lab.result("Nat", "add", "structure", "commutative_semigroup")
finally:
    lab.close()
```

The scan frontier, operation provenance, law, structure, invariant and
hypothesis tasks, attempt counts and phase survive restart. Use the same
durable theorem-memory database. Newly checked results are theorem memory
records, so existing structural and semantic laboratories can reuse them;
this laboratory also scans new records. Results revalidate their exact
goal and dependency closure. Quarantined premises cannot authorize replay.
Deferred/unavailable attempts stay pending. Single coordinator only;
the scan phase can be delayed by an unavailable earliest source.
Proof search rejection is not automatically retried after library changes.

## Scope and verification

No numerical catalog/record ceiling is imposed; the initial carrier,
operation, structure and invariant grammar is finite. Universe polymorphism,
arbitrary term/operation generation, groups, rings, fields, modules,
vector spaces, typeclass synthesis, general morphism search, necessary
hypothesis proofs and continuum PDE invariant synthesis remain outstanding.
The demonstrated abstract theorems are standard algebra, not new discoveries
in the mathematical literature.

Five ordinary regression methods and one environment-gated actual-kernel
method cover scope, exact recipe binding, hypothesis subsets, restart,
structure and invariant dependencies, quarantine, unavailable backend,
abstract homomorphism and translation laws, portable replay, and rejection
of the false natural-addition idempotence obligation. Mocked replay tests
validate plumbing only. The independent CI job uses the pinned Mathlib
revision and Lean toolchain.
