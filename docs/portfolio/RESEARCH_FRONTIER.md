# Autonomous mathematical research frontier

Opt-in finite GF(2) research-objective selection building on the recursive
optimizer (#352). Supply one to eight seed problems. Their conclusions are
priority hints, not assumed facts. Normalize and sort axiom rows; every
returned certificate refers to the reported canonical problem, not the
original row order. Duplicate normalized seed statements are skipped.

## Research loop

1. Check seed consistency. Inconsistent seeds yield replayed contradiction
   evidence and are not explored.
2. Use the replayed exact-name topology to propose unresolved non-goal
   premises as hypotheses. Also propose pairwise XOR sums of grounded facts.
3. Schedule seeds by fewest evaluations, then prioritize topological gaps,
   countermodel refinements, and pairwise consequences; prefer the seed
   goal and smaller equations within a class.
4. Route each selected objective through RecursiveOptimizer and independently
   replay its certificate or explicit countermodel. A refuted entailment
   may trigger a separately tested opposite-RHS hypothesis. It does not
   establish that hypothesis.
5. Only verified equations enter the session's grounded set. Recombine them
   recursively, with parent equations and depth recorded. All actual proof
   obligations still use the original seed axioms, not the generated facts
   as extra assumptions.

Optional persistence admits checked certificates through Knowledge.admit
with participating route provenance. No quarantine override or existing
record rewrite. Optional route-feedback persistence is independent of
lemma admission. No global mathematical novelty is inferred; the report
only records whether an exact verified statement was already available.

```python
from remetheon.memory.research_frontier import explore_frontier

report = explore_frontier(knowledge, seeds, max_evaluations=24,
                          persist=False, persistent_feedback=False)
```

```sh
python -m unittest discover -s tests -p 'test_research_frontier.py' -v
python -m remetheon.memory.frontier_benchmark --output artifacts/discovery/frontier.json
```

Six test methods cover recursive synthesis, countermodel refinement,
inconsistent seeds, duplicate seeds, verified admission, resource limits
and seed scheduling. The synthetic benchmark compares recursive versus
depth-one candidate generation on three seed controls, with oracle and
proof/model replay. The two arms can select different objectives; this
is a capability control, not equal-work speed or held-out proof success.

Limits: eight seed problems, 48 evaluated candidates, 4096 total new
pair checks and generation depth eight. The global pair budget is shared
and initial seed expansion is in input order; candidate evaluation fairness
does not guarantee equal generation work. Empty-variable equations are
excluded as new objectives. Topology hypotheses are initialized once per
seed, not dynamically recomputed after every admission. Search may miss
reachable candidates or stop with pending work. These limits do not bound
all topology, retrieval, replay or cold solver cost. No general theorem
discovery, persistent autonomous scheduling, global novelty, higher
homology, external validation, speedup or P versus NP claim.
