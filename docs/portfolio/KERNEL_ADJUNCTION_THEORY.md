# Kernel adjunctions, induced structures and Yoneda abstraction

This laboratory builds on the finite categorical and universal-property
laboratory. Enumeration suggests candidates; exact data-only theorem goals
and pinned Lean/Mathlib replay are required for admission.

## Finite adjunction discovery

For every admitted ordered pair of finite categories C and D, the lab
enumerates functors L : C -> D and R : D -> C, unit natural transformations
Id_C -> RL, and counit natural transformations LR -> Id_D. It filters
candidate pairs by both triangle identities, then regenerates quantified
propositions over all finite objects:

- epsilon_(L X) composed with L(eta_X) equals id_(L X).
- R(epsilon_Y) composed with eta_(R Y) equals id_(R Y).

The two functors and both natural transformations are exact checked
dependencies of the triangle theorem. Neither a Python filter result
nor existence of the unit and counit alone establishes an adjunction.

## Monads and comonads

An adjunction determines the endofunctor T = RL, unit eta, and
multiplication R epsilon L. Dually it determines S = LR, counit
epsilon, and comultiplication L eta R. The generated packets have
independently replayed adjunction and naturality dependencies.
Their goals quantify both unit/counit laws and the associativity/
coassociativity equation at every object. The scheduler discovers
these induced structures, not arbitrary monads on arbitrary carriers.

## Natural transformation composition and functor categories

Vertical composition is componentwise composition in the target
category. The finite functor-category enumerator lists all functors
and natural transformations between the supplied finite categories,
constructs exact identity and composition tables, and checks category
laws through the previous finite kernel interface. Every listed
functor and transformation is an independently checked dependency.
The Python enumerator is rerun to validate the packet. The kernel
bundle establishes the listed witnesses and table laws; it does not
separately prove an abstract completeness or full-subcategory theorem
about the enumeration.

## Dependent-hom Yoneda theorem family

The abstract generator uses explicit object carrier O, dependent hom
family H : O -> O -> Type v, identity and typed composition. For a
natural family from H(-,A) to H(-,B), with the two identity laws, it
constructs the theorem that there is a unique morphism u : H(A,B)
representing the family by postcomposition. The witness is the
family evaluated on id_A. Uniqueness follows by evaluating any other
representation at id_A. This is the full-faithfulness correspondence
at the level of natural families, not a generated Mathlib Yoneda
functor or global category instance.

For an explicit contravariant action R on a family P, the remaining
three propositions independently establish:

- Reconstruction: a natural family tau is pointwise determined by
  tau_A(id_A).
- Naturality: an element p of P(A) gives the natural family
  f : X -> A mapped to R(f)(p), assuming contravariant composition.
- Evaluation: this reconstructed family evaluates at id_A to p,
  assuming the identity law.

The recipes are exact fixed proof terms and independent object,
hom and value universe numerals. Representable values use the hom
universe. The framework does not yet generate a single
universe-polymorphic declaration or a formal natural isomorphism
between functors of presheaf categories. These are standard results,
not novel mathematics.

## Durable research frontier

```python
from remetheon.memory.kernel_categorical_theory import CategoryLab
from remetheon.memory.kernel_adjunction_theory import AdjunctionLab

categories = CategoryLab("categories.sqlite", theorem_memory)
adjunctions = AdjunctionLab("adjunctions.sqlite", categories)
try:
    categories.step()
    adjunctions.step()
    yoneda_id = adjunctions.propose_yoneda("reconstruction", 1, 0, 2)
finally:
    adjunctions.close()
    categories.close()
```

Use the same persistent theorem memory and category database after
restart. Pair expansion, deterministic candidate cursors and Yoneda
obligations are durable. Each result replays its exact theorem and
dependency closure. Deferred/unavailable attempts remain pending;
rejected attempts are not admitted. Single coordinator only.
Enumeration may be combinatorially expensive and reconstructs its
prefix after restart. There is no fixed application-level category
or result count ceiling, but finite resources and kernel limits apply.

## Regression and verification

The prior categorical CI failure exposed a decision procedure that
stalled on classical Decidable instances after expansion of nonempty
Fin quantifiers left empty tails. The preceding branch receives a
repair with full simplification/numeric normalization fallbacks;
this branch shares that tactic. No kernel check is bypassed.

Six ordinary regression methods and one environment-gated actual
kernel method cover a nontrivial adjunction between a two-object
chain and a singleton, induced structures, natural transformation
composition, exact functor-category packets, dependent Yoneda goals,
dependency mismatches, durable search, quarantine, unavailable
backends, portable replay and a false unit control. The dedicated
CI job uses the pinned Lean/Mathlib revision. Mocked tests only
exercise plumbing. No successful new kernel run is asserted here.

General infinite-category synthesis, abstract adjunction-to-monad
proofs, arbitrary monad discovery, Eilenberg-Moore/Kleisli categories,
horizontal composition and general higher-category theory remain
outside this implementation.
