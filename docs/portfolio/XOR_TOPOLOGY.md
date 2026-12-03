# Mathematical knowledge topology and gap-directed proof synthesis

Stacked follow-up to adaptive discovery PR #350. The opt-in topology route
runs after the exact and renamed planners and before their single cold
fallback. Existing default routing remains unchanged.

## Representation and diagnostics

Each replayed XOR support becomes a directed conjunctive rule from the
certificate-selected premises to its conclusion. Only rules whose variables
belong to the target universe are included. The diagnostic undirected simple
incidence graph has one vertex per equation and per source rule; edges join
rules to their incident equations. Report beta0 (component count) and
beta1 = E - V + beta0 (graph cycle rank). These are graph invariants, not
semantic theorem gaps, and no higher-dimensional complex is asserted.

Grounded reachability uses conjunctive forward closure from actual axioms.
Backward relevance from the unresolved goal identifies missing premises and
unprovided frontier equations. The report identifies truncated candidate
selection, unavailable/revoked source IDs and out-of-universe sources.
Cycles do not create facts. Diagnostics alone do not certify entailment or
target consistency.

## Feedback loop

When relevant checked rules stall, search bounded pairs of grounded equations
for an XOR sum that fills a missing non-goal premise. Replay the candidate
against the actual target axioms with the existing registry and consistency
witness, then recompute relevance and resume rule firing. Trace ancestry and
flattened original row parity support final independent replay; only the final
verified goal may be persisted, with participating source dependencies.
Quarantine continues to invalidate dependent reads. This is local search
feedback, not a persisted strategy learner. No assumptions are imported from
missing premises, and failed routes are not evidence of non-entailment.

```python
from remetheon.memory.xor_topology import analyze_topology
from remetheon.memory.adaptive_discovery import AdaptiveDiscovery

report = analyze_topology(knowledge, problem)
result = AdaptiveDiscovery(knowledge).prove(problem, topology=True)
```

```sh
python -m unittest discover -s tests -p 'test_xor_topology.py' -v
python -m remetheon.memory.topology_benchmark --output artifacts/discovery/topology.json
```

The four-case designed benchmark compares unchanged adaptive routing with
the optional topology route on frozen memory. The bridge case is designed
to require a width-three intermediate missing from the input; three negative
controls cover missing premise, opposite conclusion and inconsistent axioms.
Every final result is checked by independent exhaustive oracle and proof/model
replay. These are configured expectations, not observed measurements.

Limits: exact-name topology only; up to 32 source IDs, 4096 rule checks,
4096 pair checks and 32 added facts. The backward frontier scan is bounded
by the selected library, but counted separately from forward rule checks.
Replay, database work, other adaptive routes and cold fallback are outside
these counters. The greedy one-bridge-at-a-time policy is incomplete.
No persistent learning, higher homology, general mathematical discovery,
external validation, runtime improvement or P versus NP conclusion is claimed.
