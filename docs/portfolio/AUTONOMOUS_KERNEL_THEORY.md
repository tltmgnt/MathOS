# Autonomous structural theory formation

This milestone connects verified Mathlib theorem memory to persistent
conjecture generation, counterexample discovery and refinement. It
extends KERNEL_COMPOSITION.md and reuses the scoped anti-unification
algorithm from theory_discovery.py. It is a structural research loop,
not a complete mathematical discovery procedure.

## Generate conjectures from verified examples

TheoryLab seeds a named theory from explicitly replayed same-profile
theorem identities or from the current theorem memory using seed_all.
An insertion-ordered pair frontier considers every pair of distinct
member propositions and the reviewed proposed hole domains Nat, Real,
Int and Prop. Scoped anti-unification preserves common binders, shares
repeated disagreement pairs, and generalizes closed disagreements.
The resulting graph is a conjecture. Domain proposals are heuristics,
not type inference; Lean must check the exact result. Source theorems
are provenance, not evidence for universal generalization.

An alpha-aware structural digest ignores unreachable DAG nodes,
binder labels and sharing differences. It deduplicates theory members
and conjectures without claiming semantic equivalence. The original
exact UMIR graph remains the kernel contract. Leading universal
telescopes can also be abstracted into closed lambda predicate proposals.
These are reusable expression data, not newly declared or certified
global mathematical definitions.

## Search and feedback

A persistent SQLite frontier alternates pair generation with conjecture
work. Pending conjectures receive turns in least-advanced order.
ConjectureAgenda searches a finite snapshot of theorem dependencies and
reviewed tactics; when the snapshot is exhausted, it can be refreshed
against a larger theorem memory. Newly proved conjectures are replayed
and admitted as theory members, providing new pairs for generalization.
A new member reactivates dormant unresolved conjectures.

For a conjecture with a nonempty leading telescope of Nat or Real
parameters, alternate proof attempts with exact numeric probes.
Enumerate all natural values and rational real values in finite height
shells using a directly resumable mixed-radix cursor. Every finite tuple
of such values occurs eventually if exploration continues. No floating
point, approximate inequality or finite sample agreement certifies a
universal result. A rejected probe is unresolved.

To refute a conjecture, substitute closed terms capture-avoidantly
into its universal telescope, and obtain a kernel-checked proof of the
negated instance using a reviewed closed arithmetic tactic (or exact
theorem reuse). The counterexample composition rule reconstructs the
instance and checks alpha-equivalence to the supplied proof's goal;
Lean then independently verifies that assuming the original universal
statement contradicts the checked instance. The negation of the exact
original proposition enters theorem memory only after successful replay.
The counterexample dependency participates in portable export/import
and quarantine.

For each pair of same-type numeric parameters with distinct witness
values, propose a weak order guard excluding that witness. Preserve the
original universal telescope and add the guard as an antecedent. These
new conjectures enter the ordinary proof and refutation loop. This
simple refinement heuristic can recover a meaningful order hypothesis,
but may also propose unhelpful or vacuous guards. The source example
values are not asserted to satisfy every proposed guard.

For example, two observed instances of a <= b might motivate the false
universal statement forall a b : Nat, a <= b. The tuple (1,0) refutes
it. The refinement adds a <= b as an antecedent, and a separate kernel
proof can establish the guarded implication. This demonstrates the
feedback mechanism; it is not a novel mathematical theorem.

## Usage

```python
from remetheon.memory.theorem_memory import TheoremMemory
from remetheon.memory.autonomous_kernel_theory import TheoryLab

memory = TheoremMemory("theorems.sqlite", mathlib_root="/trusted/mathlib4")
lab = TheoryLab("theory.sqlite", memory, "algebra")
lab.seed_all()
event = lab.step()  # One pair proposal or one conjecture work step.
# A later invocation can reopen the same files and continue.
lab.close()
memory.close()
```

A result is independently replayed against its exact conjecture before
being returned as proved or refuted. Stored scheduling and provenance
metadata are not proof evidence. A deferred numeric probe retains its
cursor; the oldest deferred pair can require retry before further pair
expansion. A pending numeric search may continue indefinitely. The
coordinator is single-writer; interruption inside a kernel invocation
can require replay. Source provenance does not create a logical
dependency unless the actual proof recipe uses that source.

## Verification

Five ordinary regression methods cover alpha-aware deduplication,
capture avoidance, numeric shell cursors, order refinement, exact
counterexample binding, persistent pair discovery/restart, simulated
proof feedback and quarantine, and rejected operational deferrals.
An actual pinned-kernel integration method checks a generalized
reflexivity theorem, refutation of a false universal Nat inequality,
portable counterexample replay and the guarded repair. The independent
CI job runs before and after pinned Mathlib setup.

```sh
python -m unittest discover -s tests -p 'test_autonomous_kernel_theory.py' -v
MATHOS_MATHLIB_ROOT=/trusted/mathlib4 python -m unittest discover -s tests -p 'test_autonomous_kernel_theory.py' -v
```

New CI is pending; no local execution is claimed. The predecessor
#470 composable-theory-replay job and corrected #468 parameter partition
kernel job passed when checked, with other workflow jobs still running.

No fixed application-level number of members, pairs, numeric height,
conjectures or refinement iterations is introduced. The reviewed domain
catalog, numeric counterexample fragment, structural anti-unification
and order-guard grammar are expressiveness restrictions. Finite memory,
kernel resources and search complexity remain constraints. Arbitrary
semantic generalization, new named definition discovery, counterexamples
over general types, unrestricted cross-profile transfer and formal
continuum PDE proofs remain outstanding. No Millennium Prize solution
is claimed.
