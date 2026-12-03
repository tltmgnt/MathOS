# Adaptive proof-strategy research and metacognition

This layer connects the persistent theorem library, recursive proof agenda and
reviewed Lean/Mathlib tactics. It chooses methods from a profile-specific
catalog, records their observed results, and transfers scheduling preferences
to other goals with the same coarse syntactic context.

## Usage

```python
from remetheon.memory.theorem_memory import TheoremMemory
from remetheon.memory.adaptive_research import AdaptiveResearch

goal = {"nodes": [
    {"op": "prop"},
    {"op": "var", "binder": 0},
    {"op": "arrow", "left": 1, "right": 1},
    {"op": "forall", "binder": 0, "domain": 0, "body": 2},
], "root": 3}

memory = TheoremMemory("research.sqlite", timeout=30)
try:
    session = AdaptiveResearch(memory, goal)
    for event in session.run(work_budget=4):
        print(event)
    print(session.ranking())
    print(list(session.history()))
finally:
    memory.close()
```

Reopen the same database and goal/profile to continue a round. The optional
work budget counts scheduling actions, not kernel instructions or elapsed
time. A method is one reviewed tactic or one recursive-agenda step. The
backend timeout is per replay call; a recursive step may make multiple
calls. A budget stop checkpoints at the action boundary. Use retry() to
start a new round after exhaustion or deferral, retaining past outcomes
and refreshing the recursive agenda with newly available knowledge.

Mathlib uses its pinned profile and the trusted checkout configured on
TheoremMemory. The catalog includes reviewed algebra and library-search
tactics. Tactic results remain replayable recipes rather than exportable
proof terms; recursive discovery continues to use explicit proof terms.

## Adaptive ranking

Context combines the goal's outer constructor, a coarse count of distinct
reachable symbols/constructors, and a flag for reviewed algebraic symbols.
For a method with s successful and f exhausted outcomes in this context,
the score is

```
(s + 1) / (s + f + 2) + sqrt(log(N + 2) / (s + f + 1))
```

where N counts all terminal success/exhaustion observations in the context
and profile. The estimate is a heuristic, not a calibrated probability of
proving a theorem. Every available method gets a turn before another
recursive step. Deferred and intermediate progress events do not count as
failures. Elapsed durations are retained for inspection; they are not
claimed as comparable whole-proof cost or used as a speedup result.

A method may report progress, exhaustion, deferral or a checked result.
Only a replayed exact theorem record can establish success. Unavailable
environments, timeouts, quarantined evidence and failed tactics cannot
establish falsity. Exact memory hits are replayed and are not counted as
new strategy wins. Observation rows are not proof certificates.

## Verification

```sh
python -m unittest discover -s tests -p 'test_adaptive_research.py' -v
MATHOS_TEST_LEAN=1 python -m unittest discover -s tests -p 'test_adaptive_research.py' -v
```

The first tests use simulated backend outcomes only to exercise ranking,
context transfer, restart, fairness, deferral and wrong-goal rejection.
The kernel test separately exercises actual Lean success and quarantine.
CI execution must be confirmed.

## Boundaries

There is no fixed round count, history length or work-budget ceiling.
The reviewed tactic catalog is finite but extensible through code; this
does not invent arbitrary tactics or learn new inference rules. The
context is a heuristic and repeated/correlated examples can bias it.
No held-out comparison, difficulty calibration or performance improvement
is established. Scheduling is serial and single-writer. A crash between
theorem admission and observation commit can lose the learning event, but
the checked theorem remains reusable; kernel calls are not checkpointed
internally. History does not authenticate a malicious database writer.

Next: hierarchical theory construction, reusable proof-pattern synthesis,
distributed durable scheduling and independent advanced theorem evaluations.
No Millennium Prize solution or mathematical novelty is asserted.
