# Kernel topos witnesses and constructive categorical logic

This laboratory extends the finite categorical discovery frontier with
exponentials, subobject classifiers, equalizers, elementary topos
profiles and Heyting algebra models. Finite enumeration is a discovery
mechanism, not evidence of kernel success. Exact finite propositions
retain the actual category and operation tables; theorem admission
requires pinned Lean/Mathlib replay and the existing axiom audit.

## Exponential objects

For A and B, a candidate E is accompanied by an evaluation morphism
E × A -> B and a chosen product X × A for every object X of the supplied
finite category. Each product is a separately replayed universal cone.
The exponential proposition quantifies every X and every f : X × A -> B,
requiring a unique h : X -> E for which there exists a pairing arrow
k : X × A -> E × A satisfying the two projection equations and
evaluation composed with k equals f. This directly checks the
transpose universal property, not merely an equality of hom-set sizes.

## Subobject classifier and equalizers

A classifier witness contains a terminal object 1, an object Omega
and a truth arrow 1 -> Omega. The terminal property is independently
replayed. The exact graph checks truth is monic, and quantifies every
monomorphism m : M -> X. It requires a unique classifier chi : X -> Omega
whose square with truth and the arrow M -> 1 is a pullback: every
commuting pair of arrows from an arbitrary object has a unique lift
to M. Monicity is quantified left-cancellation on parallel arrows.

Equalizer witnesses are independently checked against all arrows
equalizing the supplied parallel pair.

## Elementary topos profiles

A candidate profile contains one classifier, a product for every
ordered object pair, an exponential for every ordered pair, and
an equalizer for every ordered parallel arrow pair. Completeness of
coverage is checked by regenerating the index lists. Terminal object,
binary products and equalizers provide the standard finite-limit
criterion; exponential and classifier obligations supply the other
elementary topos conditions. The final theorem is a conjunction of
all exact component propositions, not a new Mathlib topos instance
or a separate formal theorem interpreting these criteria as a
Mathlib class.

The ambient categories have finitely many objects and arrows. This
is a very restrictive setting: the singleton category gives a
positive control; a two-element chain has exponentials but no
subobject classifier. This is not a construction of the nontrivial
topos of all finite sets (which has infinitely many objects up to
isomorphism). Missing candidates are not admitted as nonexistence
theorems.

## Heyting algebras and non-Boolean logic

The independent Heyting model generator uses the reachability order
on a finite category's objects, requiring antisymmetry. It discovers
bottom, top, meet, join and residual implication. Exact propositions
check reflexivity, transitivity, antisymmetry, bounds, the meet and join
universal properties and residuation:

    z meet x <= y  iff  z <= (x implies y)

For every discovered non-Boolean candidate it can generate a separate
negated equality showing that a join (a implies bottom) is not top,
bound to the independently replayed Heyting model theorem. In the
three-element chain 0 < a < 1, a implies 0 = 0, so a join not-a = a,
not 1. This is a countermodel to excluded middle in the finite
Heyting-algebra semantics, not a refutation of classical logic or
Lean's classical axioms.

Five abstract recipes construct constructive modus ponens, currying,
disjunction elimination, double-negation introduction and abstract
residuation elimination. The last uses an arbitrary carrier in Type 0,
a reflexive relation, meet and implication, with an explicit adjunction
hypothesis. These are standard propositions. The independent Heyting
models are not claimed to be subobject lattices of the admitted finite
topos profiles.

## Durable research

```python
from remetheon.memory.kernel_categorical_theory import CategoryLab
from remetheon.memory.kernel_topos_logic import ToposLab

categories = CategoryLab("categories.sqlite", theorem_memory)
lab = ToposLab("topos.sqlite", categories)
try:
    categories.step()
    event = lab.step()
finally:
    lab.close()
    categories.close()
```

Use the same persistent category and theorem databases on restart.
The frontier schedules exponentials, classifiers, equalizers, topos
profiles, Heyting models and countermodels per admitted category, plus
constructive abstract logic tasks. Candidate cursors, attempt counts,
proof IDs and phase are durable. Results revalidate the exact goal and
dependency closure. Deferred/unavailable checks remain pending;
rejected checks do not imply falsity. Single coordinator only; the
finite enumerators can be expensive and replay their prefixes.
No fixed application-level category or result count ceiling is imposed.
Lean heartbeat, term size and computational resource limits remain.

## Scope and verification

Six ordinary regression methods and one environment-gated actual
kernel integration method cover exact goal binding, exponential
witnesses, classifier and profile coverage, a three-element Heyting
countermodel, constructive logic, restart, quarantine, deferred
backend behavior, portable replay and false controls. Mocked replay
tests validate plumbing only. A dedicated CI job installs the pinned
Lean and Mathlib revision.

General infinite topoi, sheaf/presheaf topos construction, genuine
universe polymorphism, categorical interpretation of dependent type
theory, full internal logic of subobjects, Eilenberg-Moore and Kleisli
categories are not implemented by this increment. The finite replay
repair from the preceding PR remains a verification dependency.
