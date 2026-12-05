# Finite category theory and universal mathematical abstraction

This milestone extends the finite algebra hierarchy (#389) with
explicit finite categories, functors, natural transformations,
equivalence discovery and arbitrary finite diagram limits and
colimits. The checker exhaustively verifies the supplied finite
category, rather than treating a diagram drawing as proof.

## Category and functor representation

A category is a JSON record of an object count, a list of arrows
(each [source,target]), one identity arrow index per object, and a
square composition table. The entry comp[g][f] is g after f, or
null for noncomposable arrows. Empty categories are supported.
Parallel arrows are distinguished by index. Shape and endpoint
validation is followed by both identity laws and all composable
associativity triples. An invalid law has a concrete counterexample.
There is no fixed object or arrow count ceiling.

```python
from mathos.research.finite_categories import (
    poset, certify, verify, identity, discover_functors,
    discover_natural, discover_equivalences, verify_equivalence,
)
c = poset(2,[[0,0],[0,1],[1,1]])
assert verify(c,certify(c))
assert len(list(discover_functors(c,c))) == 3
f = identity(c)
assert next(discover_natural(c,c,f,f))["status"] == "natural_isomorphism"
```

Functors check object and arrow maps, endpoints, identities and
every composable pair. Composition is exact map composition.
Natural transformations check component types and all naturality
squares. Natural isomorphisms require two-sided inverses at every
component (which entails naturality of the inverse). Equivalence
witnesses give a forward and backward functor, a natural isomorphism
Id_C -> GF and a natural isomorphism FG -> Id_D. This is a
quasi-inverse equivalence, not a claimed adjoint equivalence with
specified triangle identities. The search enumerates functors,
component choices and equivalence data lazily. It need not identify
isomorphic objects or require equal object counts.

## Universal constructions

```python
from mathos.research.finite_categories import functor, poset
from mathos.research.category_limits import discover_limits, verify_universal

# Diamond order: 0 below 1 and 2, both below 3.
c = poset(4,[[0,0],[1,1],[2,2],[3,3],[0,1],[0,2],[0,3],[1,3],[2,3]])
j = poset(2,[[0,0],[1,1]])
d = functor(j,c,[1,2],[c["identities"][1],c["identities"][2]])
p = next(discover_limits(j,c,d))
q = next(discover_limits(j,c,d,dual=True))
assert p["cone"]["apex"] == 0
assert q["cone"]["apex"] == 3
assert verify_universal(j,c,d,p)
assert verify_universal(j,c,d,q)
```

The input diagram is an exact functor J -> C, with arbitrary finite
shape J. Every cone specifies an apex and a leg for every diagram
object. Each arrow in J induces a checked commuting triangle.
Cocones reverse leg direction and the triangle equation.
A proposed limit must admit exactly one mediator from every cone
in C satisfying all factorization equations. A colimit uses the
dual property. The verifier re-enumerates all cones and all
possible mediators, checks existence and uniqueness, and binds the
exact diagram digest. A failed candidate includes a cone with
zero or multiple mediators. This supports products, coproducts,
pullbacks, pushouts, equalizers and coequalizers when represented
by the corresponding diagram and when the ambient category
contains the required object. The empty diagram checks terminal
and initial objects. No limit is inferred merely from commuting
legs or from an interrupted search.

## Algebra-to-category bridge

```python
from mathos.research.finite_algebra import cyclic_group
from mathos.research.finite_categories import algebra_category, verify_algebra_category

objects = [cyclic_group(1),cyclic_group(2)]
p = algebra_category(objects)
assert verify_algebra_category(objects,p)
assert len(p["category"]["arrows"]) == 5
```

The bridge enumerates every reviewed algebra homomorphism between
each pair of supplied same-kind finite algebras, retaining the
actual component maps, then constructs identities and composition
from those maps. This is a full subcategory on the listed objects,
not the category of all groups, rings, fields or modules. Repeated
or isomorphic objects may occupy different positions. Module maps
retain #389's variable scalar ring convention. A universal property
in this finite subcategory is only relative to its objects and
arrows; it need not hold in the entire algebraic category.
A separate group_category constructor realizes a finite group as
a one-object category.

## Verification and scope

formal/CategoryAbstraction.lean supplies pinned Mathlib contracts
for associativity, functoriality, naturality, limit factorization
and limit/colimit mediator uniqueness. These are general
categorical laws or consequences of supplied Mathlib hypotheses,
not a refinement proof for the finite Python checker. Domain
evidence remains distinct from kernel-admitted theorem records.

```sh
python -m unittest discover -s tests -p 'test_finite_categories.py' -v
# In the pinned Mathlib checkout:
lake env lean /path/to/MathOS/formal/CategoryAbstraction.lean
```

Regression fixtures include nonassociative tables, functor
enumeration, invalid naturality, equivalence of categories with
different object counts, nonunique mediators, empty diagrams,
products, coproducts, pullbacks, pushouts, absent limits, finite
algebra morphism composition, certificate tampering and a
70-object category. CI execution must be confirmed.

The enumeration has no predetermined candidate, diagram-size,
object or arrow count ceiling. Composition tables are quadratic
in arrow count, associativity checks can be cubic, and candidate
functor, natural transformation and cone spaces can be exponential.
The implementation shares arithmetic and checking routines between
producer and verifier and materializes finite tables and mediator
lists. There is no durable intra-search checkpoint, automatic
invention of arbitrary diagram shapes, general transport of
theorems along equivalences, infinite category construction,
higher-category reasoning or end-to-end Lean refinement.
No new mathematical theorem or Millennium Prize solution is claimed.
