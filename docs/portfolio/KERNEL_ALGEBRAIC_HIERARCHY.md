# Kernel algebraic hierarchy and structure transfer

The hierarchy lab expands the invariant lab's explicit-operation approach
into multiple interacting operations, inherited law profiles, reviewed
morphism candidates, abstract transport theorems and checked countermodels.
All admissions regenerate exact UMIR graphs and fixed proof templates in
the pinned Lean/Mathlib environment. No caller-provided Lean source, new
axioms or predeclared successful evidence is accepted.

## Hierarchy formation

A freshly replayed theorem mentioning a reviewed carrier schedules the
following candidates, without treating the source occurrence as evidence:

- Nat: commutative semiring.
- Int: additive commutative group, commutative semiring, commutative ring,
  regular module over itself.
- Real: the preceding profiles, plus field.

A commutative ring profile combines a commutative semiring and an additive
group profile on the same operations and constants. A field adds
nontriviality and a multiplicative inverse for every nonzero element.
A regular module adds the scalar action laws for multiplication on the
carrier itself. Each local law is independently checked; inherited parent
profiles must also replay. Bundles are explicit nested conjunctions,
not named Lean structures or installed typeclass instances. The
hierarchy_forget rule extracts a direct parent by exact checked
conjunction projection; transitive parents can be extracted in sequence.

## Morphism candidates and universal structure transfer

The initial reviewed map grammar contains three identity maps, the Nat
embeddings into Int and Real, the Int embedding into Real, and negation
on Int and Real. A semiring-homomorphism profile independently checks
addition, multiplication, zero and one preservation. An additive
isomorphism profile checks addition and zero preservation together with
both inverse identities (the reviewed self maps are involutions). Negation
is not proposed as a semiring homomorphism.

The abstract distributivity-transfer grammar quantifies two arbitrary
carriers, both binary operations on each carrier, a map, and where
needed a left or right inverse. It generates three propositions:

1. An operation-preserving map transfers distributivity to its image.
2. If the map has a right inverse, distributivity descends to the entire
   target carrier.
3. If the map has a left inverse, distributivity of the target reflects
   to the source carrier.

Each source and target universe level can be selected independently as
a nonnegative numeral. This is a family of carrier-polymorphic
propositions at explicit levels, not a single universe-polymorphic
Lean declaration.

The automatic frontier specializes the image theorem at a reviewed
concrete map and applies the verified addition/multiplication preservation
laws and source distributivity law. The resulting theorem is a durable,
portable theorem-memory record with the exact proof dependencies.
Descend/reflect are available as abstract theorem recipes; automatic
concrete specialization of those two modes is not scheduled yet.

## Necessary hypotheses and countermodels

For the preceding commuting/idempotent left-translation invariants,
the lab schedules every guard subset that omits a known sufficient
condition from associativity, commutativity and idempotence.
Independent negations are constructed using explicit countermodels:

- Boolean left projection is associative and idempotent but its
  translations need not commute.
- Natural addition is associative and commutative but its translations
  need not be idempotent.
- The three-element Steiner operation returns the common value on equal
  inputs and the third element otherwise. It is commutative and
  idempotent but violates the relevant translation identities.

The finite laws and distinguishing instances are proved in Lean.
The negation of the original universally quantified guarded proposition
must replay in the kernel. Failure of proof search alone never establishes
necessity. The necessary_guards method reports a law only if a checked
countermodel exists with every other reviewed law retained. Sufficiency
is provided separately by the invariant lab's checked generic theorems;
together these can establish minimality relative to the reviewed guard
vocabulary, not uniqueness among arbitrary mathematical hypotheses.

## Persistence and usage

```python
from remetheon.memory.kernel_algebraic_hierarchy import HierarchyLab

lab = HierarchyLab("hierarchies.sqlite", theorem_memory)
try:
    event = lab.step()
    field = lab.result("profile", ["Real", "field"])
    image = lab.result("image", ["Nat", "Int", "nat_cast"])
    necessary = lab.necessary_guards("commuting_translations")
finally:
    lab.close()
```

Use the same theorem-memory database on restart. The scan, carrier
provenance, pending task, dependency, proof, attempt count and alternating
phase are durable. Every retrieved result replays and checks its exact
goal; quarantine invalidates dependent replay. A temporarily unavailable
backend leaves tasks pending, while exhausted/rejected attempts remain
unresolved. Single coordinator only. The scan can be delayed by an
unavailable earliest source; failed tasks are not automatically retried
after extending the proof grammar. Newly admitted records can be reused
by existing structural, semantic and invariant laboratories.

## Limits and verification

There is no fixed theorem-memory record ceiling. The initial carriers,
profiles, map grammar, invariant vocabulary and countermodels are finite
reviewed families. Arbitrary group/ring structures, arbitrary scalar/vector
carriers, noncommutative structures, genuine universe-polymorphic
declarations, general homomorphism/isomorphism discovery, category-level
structure transfer and arbitrary hypothesis countermodels remain outstanding.
These are standard algebraic results and mechanisms, not new theorems
claimed in the literature or a solution to an open problem.

Six ordinary regression methods cover graph/recipe binding, hierarchy
and map scope, exact parent extraction, countermodel cases, restart,
dependency/quarantine behavior and deferred backends. One environment-gated
actual-kernel method checks abstract transfer at unequal universe levels,
countermodels for each necessary reviewed hypothesis, an additive-group
bundle, field-specific laws, negation-map laws, concrete Nat-to-Int
image transfer, portable replay and rejection of a false map law.
An independent CI job performs pinned kernel replay. Mocked tests establish
plumbing only.
