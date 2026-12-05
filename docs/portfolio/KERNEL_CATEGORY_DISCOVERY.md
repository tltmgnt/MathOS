# Kernel categorical discovery and dependent universal properties

This opt-in laboratory schedules a reviewed grammar of constructions in
families of types, with exact UMIR goals and data-bound proof recipes.
The propositions are not admitted because they match a mathematical
pattern: each must pass pinned Lean/Mathlib replay and axiom auditing.

## Constructions

- Function identity and composition: left and right identity and
  associativity of explicitly represented function composition.
- Product with a fixed type: preservation of identities and composition;
  when object levels agree these are the ordinary product endofunctor laws.
- First projection: pointwise naturality for the product mapping.
- Vertical composition: for an arbitrary index type and dependent
  arrow family H i j, compose two families of component functions
  satisfying naturality for every arrow. The result satisfies naturality.
  No assumption that the arrows already form a category is necessary
  for this implication; in particular no category structure is inferred.
- Binary product: for all maps X → A and X → B, construct a mediator
  X → A × B, prove both projection equations, and prove equality of
  every competing mediator with the constructed one.
- Binary coproduct: dual construction using Sum and its inclusions.
- Dependent product: for I and A : I → Type, and all component maps
  X → A i, construct X → (∀ i, A i), prove every projection equation
  and prove uniqueness by dependent function extensionality.

The three explicit nonnegative universe levels can be chosen independently.
They are numerals in generated goals, not genuine Lean universe variables.
For the composition laws a fourth object uses the first level; for the
product functor the third object uses the first level.

## Persistent discovery

```python
from remetheon.memory.kernel_category_discovery import CategoryLab

lab = CategoryLab("categories.sqlite", theorem_memory)
try:
    lab.schedule([0, 1, 2])
    event = lab.step()
    product = lab.result("product", [0, 1, 2])
finally:
    lab.close()
```

The default frontier has seven level-zero goals. The alternating scheduler
scans same-profile replayed theorem records for explicit universe levels,
then schedules reviewed constructions at newly observed levels. An operator
can also submit mixed level triples. The occurrence of a universe in a
source is candidate provenance, not a proof dependency. All successful
results live in the shared theorem memory and are available for subsequent
structural, semantic and algebraic exploration. Existing composition
rules can project an individual identity law and preserve its dependency.

The SQLite agenda persists task, attempt count, source scan status, phase
and proof ID. Use the same theorem memory across restarts. Rejected tasks
remain unresolved; temporarily unavailable or deferred tasks stay pending
and are rescheduled by least attempts. Quarantined evidence fails replay.
Single coordinator only. This is not exhaustive universe enumeration or
a general category/functor search. No fixed number of explicit triples
or theorem records is imposed by this laboratory.

## Verification and trust boundaries

Four ordinary test methods check exact recipe/graph binding, level
validation, existence and uniqueness syntax, restart, dependency
projection, quarantine and deferred backends. One environment-gated
kernel test checks all seven constructions at unequal levels and portable
replay of a projected law. The independent CI job installs the exact
existing Mathlib profile. Simulated checks verify plumbing, not mathematics.

No caller-supplied Lean source or new axioms are accepted. Constants
for product projections and sum inclusions are reviewed additions to
the pinned profile's allowlist. The generated proof templates are fixed.
The goal is not changed to fit a successful proof.

This is a narrow category-of-types and dependent-diagram grammar, not
automatic installation of named CategoryTheory instances, arbitrary
categories/functors, general natural transformation discovery, equalizers,
general limits/colimits, new global definitions, or genuine universe
polymorphism. The binary and dependent products are standard mathematics;
no novel theorem or solution to an open problem is claimed.
