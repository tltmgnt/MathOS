# Recursive mathematical knowledge optimization

Opt-in follow-up to the topological discovery engine (#351). The default
AdaptiveDiscovery implementation and verified memory admission rules are unchanged.

## Retrieval and equivalence

Scan at most 128 XOR IDs, excluding the exact target ID, and replay each
support before using it. Rank exact-name candidates by goal match, variable
universe fit, grounded premise count and variable overlap; rank renamed
candidates by variable-count fit, conclusion shape/RHS and premise count.
Retain at most 32 candidates per route. The ranking controls membership,
not downstream rule order (existing planners sort IDs internally).
Canonicalize selected certificate support up to injective variable renaming
using at most 720 permutations per record. Deduplicate only the renamed
route; retain differently named rules for exact-name routes. An unavailable
canonicalization never establishes equivalence. This is structural support
equivalence, not general theorem equivalence.

## Feedback

Use Beta(1,1)-smoothed success frequencies to order exact, renamed and gap
routes for a coarse context of variable count, axiom count and goal width.
Ties preserve the listed order. Every attempted route updates its counter;
counts are halved at 1024 attempts. Cache stays first, cold fallback stays
last. Successful reuse must pass target registry replay. The optimizer does
not change underlying proof rules, or reorder steps inside a route.

Optional SQLite feedback is stored in a separate versioned table under the
existing single-trusted-writer assumption. It survives process restart but
is not included in lemma exports/rebuilds. With persistent_feedback=False
(the default) counters are session-local. persist=False suppresses lemma
admission independently of feedback persistence. The history is untrusted
as mathematical evidence and can become stale as libraries change.

## Repair proposals

Read-only reconstruction examines blocked XOR records, verifies their
identity and independently reconstructs a certificate from their original
statement. Returned candidates are for review only; no tombstones are
cleared, no dependencies rewritten, and no existing record is reinstated.
An unavailable record is not necessarily a false theorem.

```python
from remetheon.memory.recursive_optimization import RecursiveOptimizer, propose_repairs

engine = RecursiveOptimizer(knowledge, persistent_feedback=True)
result = engine.prove(problem, persist=False)
review = propose_repairs(knowledge)
```

```sh
python -m unittest discover -s tests -p 'test_recursive_optimization.py' -v
python -m remetheon.memory.optimization_benchmark --output artifacts/discovery/optimization.json
```

Five synthetic paired controls compare against adaptive topology routing.
The second positive control is a row permutation of the first, deliberately
testing feedback rather than independent generalization. Each result is
checked with an independent exhaustive oracle and proof/model replay.
Six test methods cover structural equivalence, contextual learning,
restart, decay, quarantine and negative/budget controls.

Scope: finite GF(2), scan limited to first 128 IDs, greedy retrieval,
coarse context and route-local budgets. Full retrieval, replay,
canonicalization and cold fallback costs are not represented by route
attempt counts. No actual speedup, independent holdout, automatic repair,
general mathematical learning, external validation or P versus NP claim.
