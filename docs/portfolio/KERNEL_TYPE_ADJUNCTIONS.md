# Symbolic adjunctions and induced categorical structures

This laboratory complements the finite adjunction search in PR #488.
It extends the universal-structure branch with six fixed symbolic
construction schemas, over arbitrary types and dependent hom families.

## Generated obligations

- Currying naturality: simultaneous precomposition in both product
  arguments and postcomposition in the result type commutes with currying.
- Unit and counit: for the product/exponential adjunction with fixed B,
  eta(a)(b) = (a,b) and epsilon(f,b) = f(b). Both triangles and both
  naturality equations are generated as exact propositions.
- Reader monad on B -> A: eta is the constant function and multiplication
  is diagonal evaluation. Both unit equations, associativity and
  naturality of eta and multiplication are generated.
- Product comonad on A × B: counit projects A and comultiplication
  duplicates B. Both counit equations, coassociativity and both
  naturality equations are generated.
- Hom equivalence: given mutually inverse functions A -> B and B -> A,
  precomposition induces mutually inverse maps between function spaces
  B -> C and A -> C, natural in C.
- Abstract triangles: given object maps L and R, typed hom families,
  identity and composition operations, arrow actions and mutually inverse
  hom correspondences phi and psi, assume right identity in the source,
  left identity in the target and the appropriate naturality in each
  variable. Define eta_X = phi(id_(LX)) and epsilon_Y = psi(id_(RY)).
  The two triangle identities follow from the explicit naturality and
  inverse equations. No full category or functor laws are inferred.

The last construction is a conditional abstract theorem, not an
enumerator of arbitrary adjunctions. The reader and product comonad
are independent standard examples, not asserted to be the monad and
comonad induced by the product/exponential adjunction. The hom-equivalence
schema concerns types, not equivalences of arbitrary categories.
These are reviewed mathematical schemas, not new literature results.

## Durable frontier

Use the same theorem memory on restart:

```python
from remetheon.memory.kernel_type_adjunctions import AdjunctionLab

lab = AdjunctionLab("adjunction.sqlite", theorem_memory)
try:
    lab.schedule([0, 1, 2])
    event = lab.step()
    record = lab.result("adjunction_triangles", [0, 1, 2])
finally:
    lab.close()
```

The cursor cycles through all six schemas and enumerates explicit universe
triples in increasing sum order. The abstract schema uses the first level
for both object types and the other two for the hom families. Other
schemas use the three levels for their type arguments. These are families
at explicit levels, not genuinely universe-polymorphic Lean declarations.

The persistent frontier alternates expansion and proof attempts,
prioritizing sequence number plus attempt count. Deferred attempts remain
pending and rejected ones remain unresolved. Results replay their exact
goal and profile in the shared theorem memory, respecting quarantine.
Single coordinator only; physical computational resources remain finite.
There is no fixed count of triples or attempts.

## Verification and limitations

Four ordinary regression methods test exact recipe binding, explicit
hypotheses, restart, retry scheduling and quarantine. One environment-gated
integration method checks all six schemas at unequal levels and portable
replay for triangles and reader monad. Mocked checks test plumbing only.
The independent CI job uses the existing pinned Lean/Mathlib revision
and the same axiom audit. No caller-supplied source or new axioms are accepted.

No automatic global Lean declarations, arbitrary category equivalence
or adjunction discovery, general adjunction-to-monad synthesis,
Kleisli/Eilenberg-Moore categories or higher-category coherence is claimed.
No open-problem solution is asserted.
