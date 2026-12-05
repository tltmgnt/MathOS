# Bounded adaptive mathematical discovery

The opt-in AdaptiveDiscovery session combines replayed exact cache lookup,
exact-name planning, renamed multi-stage planning and one cold fallback.
The two reuse routes are ordered by smoothed session-local success frequency.
Feedback is not persisted and does not modify proof verification or claim
mathematical learning. The exact planner retains its previous default fallback;
the new router disables that fallback to avoid duplicate cold search.

Renamed planning enumerates bounded injective groundings of checked selected
support rules, then performs layered forward composition from actual target
axioms. Each intermediate tracks original-row parity, mapping, source IDs and
trace ancestry. A final consistency witness and registry replay are mandatory.
The optional discovery method proposes pairwise XOR consequences of supplied
axioms, excludes existing axioms and certifies each candidate through the router.
Persistence is opt-in and records the existing provenance policy.

```sh
python -m unittest discover -s tests -p 'test_adaptive_discovery.py' -v
python -m remetheon.memory.adaptive_benchmark --output artifacts/discovery/adaptive.json
python -m remetheon.memory.adaptive_benchmark --timing
```

The seven-case synthetic benchmark intentionally includes an exact cache hit,
one exact-name plan, two renamed plans and three negative cold controls.
All emitted results are checked by the exhaustive oracle and proof/model replay.
The benchmark retains frozen memory and reports route attempts, feedback and
cold search calls. Optional timing includes the route and replay but excludes
training, oracle and report creation; single-run timings are not performance
evidence. No independent held-out corpus or cross-domain generalization.

Limits: finite GF(2), 32 candidate IDs, 4096 candidate mappings, 16384 grounded
rule checks, depth 8 by default (32 maximum). Exact planning has its existing
4096 rule-check limit. Bounds are route-local and do not bound all lookup,
replay, consistency search or cold solver cost. Automatic library selection
is deterministic ID order. Proposal generation is algebraic enumeration,
not general theorem discovery. No production readiness, external scientific
replication, global mathematical novelty or P versus NP claim.
