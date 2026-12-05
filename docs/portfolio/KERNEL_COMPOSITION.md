# Composable generated kernel proofs and persistent conjecture exploration

Earlier theorem memory composes explicit UMIR proof terms. Tactic and
generated algebraic recipes were replayable but had no exportable proof
term. This milestone adds an opt-in kernel_compose recipe under the
existing pinned Mathlib profile, without changing legacy record identities.

## Dependency DAG composition

A composition recipe references exact content-addressed theorem records.
Every referenced dependency is first replayed by TheoremMemory, with
the same profile and quarantine checks as existing recipes. The backend
then reconstructs a dependency-first data-only packet. It validates each
record digest, graph, recipe shape, exact dependency list, ordering and
complete transitive closure. Missing, extra and reordered dependencies
are rejected. No claimed verification flag or user-supplied Lean source
is accepted.

The generated Lean declaration contains one named local proof for every
distinct dependency. Each has its exact original type, and its proof is
regenerated from its reviewed recipe. Legacy explicit terms, reviewed
Mathlib tactics, preordering, root covers, univariate QE, multivariate
polynomial witnesses, dependent strategies, implicit root strategies
and parameter partitions are supported. Earlier composed records are
rebuilt from local theorem names in the same dependency DAG. Shared
dependencies occur once in the final source, rather than duplicating
their generated proof for each use. The new conclusion and all local
proofs must pass the pinned kernel and transitive axiom audit.

The supported rules are application, closed-term specialization,
conjunction/disjunction/equivalence construction, equality transitivity,
congruence, structural projection and reviewed tactic derivation.
The latter exposes the selected premises and their transitive closure
to a fixed tactic catalog (propositional, linear, nonlinear, simplify
and assumption). Lean is the type authority: invalid applications,
bad argument types or false conclusions cannot be admitted merely
because their dependencies were valid. The proof uses classical logic
within the existing audited axiom policy.

This route deliberately does not change the term-only composition API
or export a raw elaborated Lean proof term. It regenerates the reviewed
proof DAG inside the checked theorem. Independent replay of dependency
records still costs kernel invocations; the new final proof checks the
closure again. It supports cross-domain reuse within the same pinned
Mathlib profile, not cross-profile proof transfer.

## Structural lemma extraction

The projection iterator traverses conjunctions and equivalences under
a common leading sequence of universal binders and implication
hypotheses. It preserves that prefix when extracting either conjunct
or either direction of an equivalence. The resulting graph is bound
exactly to the path and verified by the kernel. In particular, a
parameter classification theorem can be decomposed into reusable
implications, coverage statements and disjointness lemmas. The
extract iterator independently admits each such lemma and yields
its theorem record identity on successful replay. It does not mine
arbitrary subexpressions inside existential or dependent binders.

```python
from remetheon.memory import kernel_composition as c
from remetheon.memory.theorem_memory import TheoremMemory

memory = TheoremMemory("theorems.sqlite", mathlib_root="/trusted/mathlib4")
# source is an already admitted Mathlib theorem record identity.
for event in c.extract(memory, source):
    if event["status"] == "kernel_checked":
        print(event["id"])
memory.close()
```

Composition and extraction preserve dependency-aware portable
export/import. Quarantining any source invalidates dependent usable
reads. A digest alone is not mathematical evidence.

## Persistent conjecture exploration

The search iterator first attempts exact theorem reuse, then enumerates
all subsets of a finite snapshot of same-profile theorem identities
(feature-ranked candidates first), and each reviewed derivation tactic.
There is no fixed subset-size cutoff. A finite snapshot can be exhausted;
that means unresolved, not false. It is not complete proof search for
arbitrary mathematics.

ConjectureAgenda stores an exact conjecture graph, the immutable
theorem snapshot and the versioned tactic catalog, bound to a
content-addressed identity. Its durable cursor contains a sorted
subset of indices and the next tactic index. It advances directly to
the next combination, without replaying earlier failed attempts.
Completed results are freshly replayed and checked against the exact
goal on access. Backend deferrals and unavailability leave the cursor
available for retry. A newer theorem snapshot creates a new conjecture
identity for the same goal, so an expanded theory can revisit previous
unresolved conjectures.

```python
from remetheon.memory.kernel_conjecture_agenda import ConjectureAgenda

agenda = ConjectureAgenda("conjectures.sqlite", memory)
job = agenda.add(goal_graph)
event = agenda.step(job)  # One reviewed proof attempt.
agenda.close()
```

This is a single-coordinator agenda, not a distributed worker protocol.
The agenda and theorem database are separate; an interruption between
theorem admission and cursor publication is recoverable by exact reuse.
The agenda accepts proposed conjectures, and does not invent arbitrary
new mathematical definitions or guarantee termination.

## Verification

Five ordinary regression methods cover data-only generated dependency
composition, shared dependencies, exact projection and hypotheses,
tampering, portable exchange and quarantine with a simulated backend,
cursor enumeration/restart, deferral and failed admission. One actual
pinned-kernel integration test composes a generated preordering theorem
with an explicit proof, extracts a reusable lemma, specializes it and
replays the dependency bundle in another theorem memory.

```sh
python -m unittest discover -s tests -p 'test_kernel_composition.py' -v
MATHOS_MATHLIB_ROOT=/trusted/mathlib4 python -m unittest discover -s tests -p 'test_kernel_composition.py' -v
```

The independent CI job runs both phases. New CI is pending; no local
execution is claimed. The corrected #465 implicit-root kernel job
passed. #468's initial partition kernel job failed because general
tauto destructed quantified propositions; this branch incorporates
the predecessor's subsequent explicit partition-assembly correction,
whose replay still requires confirmation.

No fixed application-level dependency depth, number of records,
projection path length or subset-size ceiling is added. Finite
memory, combinatorial search, repeated replay and kernel elaboration
budgets remain genuine constraints. General theorem synthesis,
cross-profile proof composition, arbitrary semantic lemma extraction,
full CAD formalization and continuum PDE proofs remain outstanding.
No Millennium Prize solution is claimed.
