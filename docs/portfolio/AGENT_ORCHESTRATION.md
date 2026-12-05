# Role-specific research agents (R25)

The local agent dispatcher builds on UnifiedResearch and ResearchQueue.
The queue retains responsibility for task identity, fenced leases and
central admission. The dispatcher accepts an ordered, data-only roster:

```python
from remetheon.memory.theorem_memory import TheoremMemory, INIT_PROFILE
from mathos.research.unified_research import UnifiedResearch, theorem_request
from mathos.research.domain_router import request
from mathos.research.agent_orchestration import AgentOrchestrator

q = UnifiedResearch("research-queue.sqlite")
scratch = TheoremMemory("scratch.sqlite")
verifier = TheoremMemory("verified.sqlite")
agents = [
    {"id":"domain","role":"domain_worker","selectors":["riemann"]},
    {"id":"formal","role":"theorem_worker","selectors":[INIT_PROFILE]},
    {"id":"domain-check","role":"domain_verifier","selectors":[]},
    {"id":"formal-check","role":"theorem_verifier","selectors":[]},
]
try:
    q.enqueue(request("prime.count", {"n":100}))
    graph = {"nodes":[{"op":"nat","value":123},
                      {"op":"eq","left":0,"right":0}],"root":1}
    q.enqueue(theorem_request(graph,method="tactic:reflexivity"))
    dispatcher = AgentOrchestrator(q,agents,scratch=scratch,verifier=verifier)
    for event in dispatcher.run(rounds=4,work_cap=10000,check_cap=10):
        print(event)
    print(dispatcher.snapshot())
finally:
    q.close()
    scratch.close()
    verifier.close()
```

The two worker roles lease matching tasks, compute candidates and stage
their results. Domain and theorem verifiers independently replay staged
results through existing admission paths. Workers cannot use this
interface to mark a task verified. Empty worker selectors mean all
supported domains or profiles; verifier selectors must be empty.
The scratch and verifier memory instances must be distinct and cannot
point to the same identified database file.

The persistent roster identity and round-robin cursor are stored in
the queue database. Each dispatch advances the cursor before doing work,
so restart preserves fairness rather than re-running a crashed lane
indefinitely. Expired worker leases are reclaimed by the existing queue.
Operational errors and allowance denials are not mathematical
counterexamples; rejected candidates are not retried automatically.
An operator may retry using the existing queue retry methods. Use the
same roster ordering to resume an existing cursor.

The round grant bounds only this invocation, not future research;
instrumented work/check allowances are renewed for each dispatch.
They do not bound all CPU, memory, wall time or uninstrumented domain
computation. Central replay may need a larger check grant, and a worker
whose lease expires must be reclaimed. Use a single trusted dispatcher
and trusted local processes. This interface is not an authentication,
authorization, sandbox, network service or distributed consensus layer.
A persisted result or event is historical; use the queue's fresh replay
interfaces before relying on evidence. No autonomous background execution
or arbitrary callable agent dispatch is provided.

Regression tests:
```sh
python -m unittest discover -s tests -p 'test_agent_orchestration.py' -v
```
Set MATHOS_TEST_LEAN=1 in a trusted pinned Lean environment for the
actual mixed-agent control. R25 remains partial until tests and
acceptance review are completed.
