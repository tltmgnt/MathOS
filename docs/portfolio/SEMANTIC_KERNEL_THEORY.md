# Semantic kernel theory laboratory

This extends the structural laboratory with a durable catalog of reusable
predicate definitions and independently checked semantic links. The names are
content-addressed MathOS aliases, not global Lean declarations. No new axiom,
caller-provided Lean source, or asserted equivalence enters theorem memory.

## Definition discovery

Replay a theorem, peel its leading nondependent universal telescope, and
extract the full proposition and its logical fragments (including guards,
conjuncts and equivalence directions as subpropositions). Each fragment is
closed under the original telescope and turned into a lambda. An unfolding
witness of the form `∀ x, (fun x => P x) x ↔ P x` is replayed before catalog
insertion. The witness checks that the definition is well-typed and unfolds
as represented; it does **not** prove P. The catalog assigns the stable alias
`predicate_<alpha-aware SHA-256>`. Retrieval regenerates the body and checks
the exact unfolding witness against the pinned kernel.

The reviewed variant grammar swaps equality/and/or/iff operands, reorders
conjunctive guards, and proposes explicit Nat pullbacks of Int/Real predicates.
These are candidate schemas. None becomes a theorem merely through discovery.

## Semantic equivalence and theorem transfer

For two schemas with compatible independent telescopes, generate the exact
pointwise obligation `∀ x, P(f(x)) ↔ Q(x)`. The reviewed maps are identity
on alpha-identical closed domains and Nat casts into Int or Real, with the
direction fixed by the source and target types. No inverse or arbitrary
domain substitution is inferred. Use reviewed proof strategies to attempt
the obligation independently of a proof of P or Q. Failure or exhaustion
does not establish inequivalence.

Only after the bridge and the source theorem replay successfully may the
`semantic_transport` composition recipe derive `∀ x, Q(x)`. The recipe
regenerates the bridge from the exact source and target, checks its
alpha-aware identity, and constructs the proof by applying the checked
source at mapped arguments and the forward direction of the bridge.
The final declaration includes the full dependency closure and is kernel
checked and axiom audited again. Portable theorem packets include both
dependencies. A quarantined source or bridge cannot authorize replay.

Example: an integer reflexivity theorem can be transferred to natural
reflexivity of order via the independently checked equivalence
`∀ n : Nat, ((n : Int) = (n : Int)) ↔ n ≤ n`.
This demonstrates the mechanism, not mathematical novelty.

## Persistent research

```python
from remetheon.memory.semantic_kernel_theory import SemanticLab

lab = SemanticLab("research.sqlite", theorem_memory, name="research")
try:
    lab.lab.seed_all()
    # Each call advances one structural, scanning, pair, bridge or transfer phase.
    event = lab.step()
finally:
    lab.close()
```

The catalog, directed pair frontier, strategy cursor, transfer queue and
phase survive restart. Newly transported theorems feed the structural
laboratory and are available for subsequent scans. The public
`propose(schema)` accepts a new candidate definition, not a theorem.
`definition(id)`, `equivalence(src,dst)` and `transfer(source,dst)`
revalidate evidence. Use the same durable theorem-memory database on restart.
Single coordinator only. Deferred pair/transfer calls remain pending; a
temporarily unavailable earliest source may delay scanning later sources.

No fixed application-level definition-count or pair-count ceiling is
introduced. Search remains incomplete and computational resources finite;
the finite strategy list and map/variant grammars intentionally restrict
expressiveness. Pair discovery can be quadratic, and failed pairs are not
automatically retried with novel strategies. General dependent signatures,
global Lean definition synthesis, polymorphic algebraic structure discovery,
arbitrary invariant discovery, general hypothesis synthesis, arbitrary
morphisms, continuum PDE formalization and semantic novelty assessment
are outstanding. No claim of solving an open problem.

## Verification

The regression suite tests alpha-aware identities, cast direction, exact
bridge binding, missing dependencies, persistent catalog and transfer
feedback, quarantine and unavailable-kernel handling. Simulated replay
tests are plumbing tests only. A separate environment-gated test uses the
pinned Mathlib kernel for definition witnesses, actual Nat/Int transfer,
portable replay and rejection of an invalid bridge. CI has a dedicated job.
