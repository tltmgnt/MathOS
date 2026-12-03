# Autonomous categorical theory and universal properties

This laboratory uses the existing finite category and diagram enumerators
as discovery hints, not as a trusted theorem verifier. It constructs
data-only UMIR propositions over explicit finite lookup tables and admits
results through the pinned Lean/Mathlib kernel and axiom audit. No
caller-provided Lean source, claimed success Boolean, new axiom or
native_decide certificate is accepted.

## Finite categories, functors and natural transformations

A category packet contains object and arrow counts, source and target
indices, identities and a composition table. Noncomposable entries use
a distinguished out-of-range sentinel in the formal lookup functions.
The goal checks source/target bounds, identity typing, both identity
laws, composition closure and noncomposable entries, and associativity
for every composable triple. Quantification is over Fin of the exact
carrier sizes; lookup functions are nested decidable conditionals
containing the actual entries.

Functor candidates carry exact source and target identities. Their
goals quantify all objects and arrows and check endpoint, identity and
composition preservation. Natural transformation goals check component
typing and every naturality square. Natural isomorphisms additionally
check componentwise inverse typing and both inverse equations.
Equivalence candidates contain quasi-inverse functors and natural
isomorphisms from the identity to the first composite and from the
second composite to the identity. The composite and identity functors
are exact dependencies of the natural isomorphism proofs. This is
equivalence via quasi-inverses, not a separately supplied adjoint
equivalence with triangle equations.

Every result is dependency-bound to the exact category, functor or
natural transformation obligations. Equivalence is assembled from
the independently checked component propositions. No failed search
implies the negation of an arbitrary categorical proposition.

## Universal property discovery

A finite diagram is an explicit functor from a finite indexing category
to an ambient category. For a candidate cone, the goal checks its apex,
all leg endpoints and all diagram commutation equations. It then
quantifies every possible apex and leg vector in the ambient category.
For each vector satisfying the cone equations, it requires an existing
mediating arrow and equality of every other eligible mediator to that
witness. The dual mode checks cocones and reverses the mediator
direction.

An empty diagram yields terminal or initial objects; a discrete binary
diagram yields products or coproducts. Other finite diagrams yield
candidate limits and colimits relative to the supplied finite ambient
category. The lab does not claim existence of all limits in an infinite
ambient category. The public discover_discrete helper enumerates the
specific empty or discrete diagram subjects.

## Dependent-hom abstraction

A separate generator quantifies an arbitrary object carrier O, a
dependent hom family H : O -> O -> Type v, identities and typed
composition. It constructs four generic theorems:

- Any two terminal objects with the stated universal property admit
  mutually inverse arrows.
- The dual statement for initial objects.
- Two products of the same ordered pair admit mutually inverse arrows,
  assuming the relevant associativity and identity law.
- The dual statement for coproducts.

The product proof obtains both mediators from the universal properties,
uses associativity and identity to show the composites and identities
have the same two leg composites, and applies mediator uniqueness.
The dual proof reverses hom and composition directions. All proofs are
fixed closed terms bound to their exact generated proposition. Object
and hom levels are independently selectable nonnegative numerals.
This is not a single Lean universe-polymorphic declaration, a generated
CategoryTheory.Category instance, or general higher-category theory.

## Autonomous exploration and recovery

```python
from remetheon.memory.kernel_categorical_theory import CategoryLab

lab = CategoryLab("categories.sqlite", theorem_memory)
try:
    # One durable phase per call: category, pair, candidate, abstraction.
    event = lab.step()
    # Optional independent universe-level proposal.
    abstract_id = lab.propose_abstract("product", 1, 0)
finally:
    lab.close()
```

The generation frontier alternates discrete and chain categories at
increasing finite object counts. Caller-supplied finite category packets
can also be added. For each ordered category pair the exploration
enumerates functors, natural transformations/isomorphisms, equivalences,
limits and colimits, using the prior deterministic finite enumerators.
The pair cursor, category data, proofs, candidate results and abstract
obligations persist in SQLite. The same durable theorem-memory database
must be used after restart. Every returned result replays its exact
goal and dependency closure; quarantine invalidates dependent evidence.
Deferred/unavailable checks leave the relevant candidate pending.
A rejected candidate is not admitted. Exhaustion is local to the
enumerated finite pair, not a universal nonexistence theorem.

Single coordinator only. There is no fixed application-level object,
category, pair or result-count ceiling. Generated categories are limited
to the reviewed families; arbitrary supplied finite categories can be
checked. Enumeration may be combinatorially expensive; finite lookup
terms can grow large, and the existing Lean heartbeat and resource
limits remain. Deterministic enumeration replays the prefix on restart.
The current abstract theorem grammar contains four universal-property
uniqueness theorems; it does not yet automatically synthesize arbitrary
functors on infinite categories, natural transformation composition
theorems, arbitrary abstract limits or colimits, adjunctions, monads,
Yoneda embeddings, or universal equivalences between theories.

Six ordinary regression methods and one actual-kernel integration
method exercise exact table/recipe binding, dependencies, duality,
persistence, quarantine, deferred backends, finite category/functor/
naturality/equivalence replay, product/coproduct goals, four abstract
theorems, portable replay and false category/universal-property controls.
Mocked replay tests validate plumbing only. The independent CI job
installs the pinned Lean toolchain and Mathlib revision.
