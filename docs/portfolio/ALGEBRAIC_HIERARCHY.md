# Finite algebraic hierarchy and structure transport

This milestone introduces explicit finite groups, unital rings, fields and
left modules, together with exact axiom checks, morphism discovery,
categorical product witnesses and typed equation transport. It extends
the dependent theory infrastructure in #388 without turning finite
model evidence into formal theorem-memory assertions.

## Construction and hierarchy

```python
from mathos.research.finite_algebra import (
    cyclic_group, residue_ring, regular_module, promote_field,
    certify, verify, reduct,
)

r = residue_ring(7)
c = certify(r)
assert c["status"] == "valid" and verify(r,c)
f = promote_field(r)
assert f["status"] == "field"
assert reduct(f["structure"], "ring") == r
m = regular_module(r)
assert certify(m)["status"] == "valid"
assert reduct(m, "module_group") == cyclic_group(7)
```

Each carrier is a nonempty finite initial segment of Nat. Operations
are row-major flat tables, including one-element tables for constants.
The signature is fixed by the reviewed structure kind. Groups are
multiplicative and need not commute; rings are unital and need not
commute; fields are nontrivial commutative rings with a total inverse
operation (inverse of zero is zero); modules are left modules over
the supplied unital ring. The trivial ring and its regular module
are supported, but it cannot be promoted to a field.

All reviewed axioms are evaluated on every assignment to their
variables. A failure carries the exact offending law, assignment and
unequal values. A valid result is an exhaustive finite-model check,
not a statistical claim. The checker reconstructs the result from
the original structure. Field promotion searches for two-sided
multiplicative inverses and rechecks the field axioms. Reducts forget
scalar or multiplicative structure with a fixed operation mapping.
The regular module construction uses the additive group of a ring
and left multiplication. These are reviewed constructions, not a
general algorithm for inventing mathematical type classes.

## Morphisms, isomorphisms and products

```python
from mathos.research.algebra_morphisms import (
    discover, direct_product, factor, morphism, verify_factor,
)

a, b, x = cyclic_group(2), cyclic_group(3), cyclic_group(6)
p = direct_product(a,b)
f = morphism(x,a,{"G":[i%2 for i in range(6)]})
g = morphism(x,b,{"G":[i%3 for i in range(6)]})
h = factor(a,b,p,x,f,g)
assert h["status"] == "isomorphism"
assert verify_factor(a,b,p,x,f,g,h)
for iso in discover(x,p["structure"],isomorphisms=True):
    print(iso["map"])
```

A morphism supplies one component map for each carrier. Every
operation, including constants, must be preserved. An isomorphism
must also be bijective on every carrier; its inverse map is
constructed and independently checked for operation preservation.
Composition validates both input certificates before producing
the composite. Lazy map search begins with constant constraints,
prunes partial assignments that violate known preservation or
injectivity constraints, and enumerates the remaining assignments.
There is no predetermined map-count cap. Search exhaustion is only
complete for the particular finite structures and search mode;
an interrupted generator does not establish absence of a morphism.

Binary direct products use explicit coordinate-pair encodings and
check both projection homomorphisms. For a supplied cone of two
homomorphisms from the same source, the factor function constructs
the coordinatewise pairing and checks the two composition equations.
Any mediator with these projections has the same coordinate pairs,
so the witness is unique for this cone. For modules the category
used here has variable scalar rings, with a morphism consisting of
a ring homomorphism and a compatible additive map of module carriers.
This is not the fixed-ring category of modules. Direct products of
two nontrivial fields are excluded from the field constructor.

## Typed equations and transfer

```python
from mathos.research.algebra_equations import (
    equation, certify_equation, transport, verify_transport,
)

# forall x y, x*y = y*x
e = equation("group",["G","G"],[
    {"op":"var","index":0}, {"op":"var","index":1},
    {"op":"mul","args":[0,1]}, {"op":"mul","args":[1,0]},
],2,3)
claim = certify_equation(x,e)
assert claim["status"] == "holds"
w = transport(x,p["structure"],e,claim,h)
assert verify_transport(x,p["structure"],e,w)
```

The term language is a flat typed DAG; nodes can only refer to
earlier nodes. Equations require matching result sorts. Every finite
assignment is tested for a true equation, or the first counterexample
is retained. A checked isomorphism transports true universal
equations by preservation of term evaluation and surjectivity
on every carrier. A counterexample is transported by mapping its
assignment and checking that its target values remain distinct.
The transport package binds both structure identities, the exact
equation and both source certificates. It does not transfer
arbitrary propositions or use a mere structural similarity as
evidence. Reduct construction exposes lower-level operations for
separately checked equations.

## Formal assurance

formal/AlgebraicHierarchy.lean contains scoped pinned Mathlib
contracts for multiplicative and ring homomorphisms, injection and
surjection transport, product uniqueness and preservation. These
contracts are not an end-to-end Lean formalization of the Python
table evaluator or exhaustive search. Domain certificates use shared
reviewed Python arithmetic and replay; they are not admitted as
Lean axioms or automatically placed in theorem memory. The APIs
are data-only and do not execute user-supplied code.

```sh
python -m unittest discover -s tests -p 'test_finite_algebra.py' -v
# In the pinned Mathlib checkout:
lake env lean /path/to/MathOS/formal/AlgebraicHierarchy.lean
```

Regression fixtures include cyclic groups and the nonabelian group
S3, composite residue rings, the four-element field, regular
modules, malformed tables, equal-order nonisomorphic groups,
relabeling isomorphisms, direct-product mediation, tampered
certificates, a 33-element carrier and a 400-operation term DAG.
CI execution must be confirmed.

No application-level carrier-size, equation-depth or candidate-count
ceiling is introduced. Finite operation tables, exhaustive axiom
checks, exponential map search, repeated replay and finite machine
resources impose practical costs. Infinite algebraic structures,
general type-class synthesis, arbitrary universal-property discovery,
cross-signature theorem transfer, full Lean refinement and
independently validated advanced mathematical discoveries remain
outstanding. No original mathematical theorem or Millennium Prize
solution is claimed.
