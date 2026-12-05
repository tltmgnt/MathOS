# Mathematical research metacognition

Opt-in follow-up to the autonomous research frontier (#353).
The original success-frequency optimizer and default frontier policy are
unchanged. A new route-observation hook receives results after reuse proof
replay. The metacognitive policy orders routes by contextual estimated
success divided by a smoothed observed work proxy:

    score = ((hits + 1) / (attempts + 2)) / ((work + 1) / (attempts + 1))

Work is one dispatch plus reported rule checks, mapping attempts and pair
checks. The units are intentionally simple and heterogeneous. They do not
measure total CPU, wall time, retrieval, canonicalization, certificate
replay, or cold search cost. No speedup is inferred from the proxy.
Counts decay at 1024 attempts. SQLite feedback is optional, separate from
success-only feedback, and can be frozen for evaluation. It is not evidence
of mathematical truth and is not included in verified-memory exports.

Route diagnostics report attempts, hits, failed work, failure reasons,
cold calls, library scans, renamed duplicates, unavailable canonicalization,
and the route with the largest failed-work proxy. These are diagnostic
observations rather than causal bottleneck proofs.

## Paired evaluation

The deterministic designed corpus has two training statements, four
calibration objectives and five evaluation objectives. Whole-problem
canonicalization checks exact disjointness under variable bijections and
axiom-row permutations (including multiplicity and RHS); this does not
exclude all logical equivalences. The audit is limited to six variables.
Both policies use the same frozen verified memory, train feedback only
on calibration and freeze it before evaluation. The same five objectives
are tested in both arms, with independent exhaustive truth-table oracle
and proof/model replay. Positive results also receive registry replay
with a consistency witness. Optional timing records single-run elapsed
time, not statistical performance evidence.

## Durable frontier jobs

FrontierJournal stores up to 64 explicitly enqueued jobs and their
diagnostic reports. Job IDs bind canonical request bytes, including
display IDs and budgets. Duplicate requests are idempotent. run_next()
executes one queued job synchronously with the current verified library,
without admitting lemmas or persisting route feedback. Reports are
hash-checked for accidental corruption, not authenticated proof records.
A failed job remains queued; retry recomputes the job, not a candidate-level
checkpoint. There is no background service, concurrent worker support,
automatic pruning, or scheduling by wall-clock time.

```python
from remetheon.memory.research_metacognition import MetacognitiveOptimizer
from remetheon.memory.frontier_journal import FrontierJournal

engine = MetacognitiveOptimizer(knowledge, persistent_feedback=True)
result = engine.prove(problem, persist=False)
journal = FrontierJournal(knowledge)
job_id = journal.enqueue(seeds, max_evaluations=24)
journal.run_next()
report = journal.read_report(job_id)
```

```sh
python -m unittest discover -s tests -p 'test_research_metacognition.py' -v
python -m remetheon.memory.metacognition_benchmark --output artifacts/discovery/metacognition.json
python -m remetheon.memory.metacognition_benchmark --timing
```

Scope: bounded finite GF(2), seven regression test methods, small designed
orbit-disjoint synthetic evaluation (not an independent external corpus),
coarse context, existing route budgets and a single trusted SQLite writer.
No higher-order abstraction algorithm, general mathematical metacognition,
hard end-to-end cost bounds, independently replicated performance, or
P versus NP conclusion is claimed.
