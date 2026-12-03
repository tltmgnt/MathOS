# Persistent indexed mathematical theorem memory

This opt-in layer builds on #362. It stores immutable, content-addressed
structured theorem graphs and proof recipes, with indexed exact-goal
retrieval, structural symbol/constructor overlap, and reverse dependency
edges. The stored record is not a proof acceptance flag. Each usable read
reconstructs and checks the exact goal in the pinned Lean Init or Mathlib
backend; the transitive dependency graph is traversed iteratively. No
fixed record-count, dependency-depth or retrieval-result cap is introduced.

## Example

```python
from remetheon.memory.theorem_memory import TheoremMemory

truth = {"nodes": [{"op": "const", "name": "True"}], "root": 0}
proof = {"nodes": [{"op": "const", "name": "True.intro"}], "root": 0}
memory = TheoremMemory("theorems.sqlite")
try:
    rid = memory.admit(truth, {"kind": "term", "term": proof})
    assert memory.replay(rid)["evidence"]["status"] == "kernel_checked"
    assert memory.reuse_exact(truth)["id"] == rid
    print(list(memory.candidates(truth)))  # Ranked hints, not proofs.
finally:
    memory.close()
```

For Mathlib, supply a trusted pinned checkout via mathlib_root and use
MATHLIB_PROFILE. Profiles cannot be mixed in proof composition.

## Composition and dependency integrity

A record may store an explicit closed proof-term graph, a reviewed tactic
strategy, or an application recipe. The latter names a stored function
theorem and stored argument theorems. The composer copies their closed
proof graphs with adjusted node indices, ascribes the exact proved types,
and submits the entire application to the kernel against the new goal.
No source theorem is imported as an axiom. The stored application recipe
is replayed, not replaced by a trusted result. Tactic-only recipes are
replayable but cannot yet serve as exported proof terms in composition.
Quarantine affects dependent reads transitively and does not mutate
immutable theorem identities. An index hit is never an inference rule.

## Verification

```sh
python -m unittest discover -s tests -p 'test_theorem_memory.py' -v
MATHOS_TEST_LEAN=1 python -m unittest discover -s tests -p 'test_theorem_memory.py' -v
MATHOS_MATHLIB_ROOT=/path/to/mathlib4 MATHOS_TEST_LEAN=1 python -m unittest discover -s tests -p 'test_theorem_memory.py' -v
```

Offline tests simulate the backend only to exercise storage and index
behavior (96 distinct records, restart, quarantine and tampering).
Kernel tests separately exercise actual Lean composition, rejection and
Mathlib persistence/replay. Execution must be confirmed in CI.

## Scope

Single trusted SQLite writer, trusted proof toolchain. Record digests bind
content but do not authenticate provenance or protect against a malicious
database administrator. Structural ranking is symbol overlap, not semantic
equivalence, alpha-normalized matching or unification. Indexes can contain
unusable hints; use replay or reuse_exact before relying on a result.
No fixed numerical cap does not imply bounded total resource cost:
composition expands proof graphs, replays dependencies, and may be expensive.
No distributed storage, automated proof decomposition, universal theorem
search, independent novelty or Millennium Prize solution is claimed.
