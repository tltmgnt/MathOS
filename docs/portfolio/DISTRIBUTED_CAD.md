# Portable distributed CAD evidence and research memory

This milestone extends PERSISTENT_REAL_CAD.md with portable task
packages, independently replayed worker contributions, interval-level
isolation checkpoints, and a separate evidence index inside the
existing theorem-memory database.

## Coordinator and portable workers

The coordinator owns the durable PersistentCAD database. claim
leases a task and exports a data-only JSON envelope with canonical
SHA-256 identity, immutable problem configuration, task metadata,
lease token and the exact completed dependencies required by the task.
Projection tasks receive the preceding higher level. Fiber tasks
receive the required projection levels and ancestor stacks. Workers
need the same compatible MathOS implementation but do not need the
coordinator database or filesystem.

```python
from mathos.research import distributed_cad as x
from mathos.research.persistent_real_cad import PersistentCAD

fs = [[{"powers":[0,2],"coefficient":"1"},
       {"powers":[1,0],"coefficient":"-1"}]]
phi = [[[0,"="]]]
job = PersistentCAD("cad.sqlite",fs,phi,["exists","exists"],3)
while (task := x.claim(job)) is not None:
    # The two envelopes can be transferred as JSON to/from another host.
    result = x.compute(task)
    assert x.verify_result(task,result)
    assert x.submit(job,task,result)["status"] == "checkpoint_committed"
certificate = job.certificate()
```

The result identity binds the entire package identity. Digests are
integrity identifiers, not signatures or authentication. A malicious
worker can rehash invented data, so the coordinator also compares
the submitted task and dependencies to the current authoritative
database, checks the live lease, recomputes projection identities
or validates supplied root covers and sign tables, and publishes
using the existing fenced transaction. The deadline is evaluated
inside the publication transaction. Invalid mathematical evidence
does not publish or consume the live lease. A worker-side verification
is relative to the package's supplied dependencies; only coordinator
admission checks their authoritative identity. Final CAD assembly
still independently replays the entire problem.

renew extends a live lease using the coordinator clock; it cannot
revive an expired or superseded lease. A worker can request renewal
through its coordinator before expiry. There is no built-in transport,
worker authentication, consensus protocol or automatic heartbeat.
Packages may be transferred manually or by an external authenticated
transport. Avoid exposing capability tokens to unauthorized parties.
The SQLite database remains local to the coordinator.

## Fine-grained isolation frontier

A fiber task can be processed by isolation_start and isolation_step
rather than compute. The checkpoint records pending rational intervals
and completed root intervals, all bound to the exact work package.

```python
# task must be a claimed fiber task (kind == "stack").
checkpoint = x.isolation_start(task)
while True:
    step = x.isolation_step(task,checkpoint)
    if step["status"] == "complete":
        result = step["evidence"]
        break
    checkpoint = step["checkpoint"]
    # Serialize this JSON for a later worker invocation.
assert x.verify_result(task,result)
```

Before any step, reconstruct the exact ordered algebraic prefix and
Sturm chain. Require ordered disjoint nonroot intervals inside the
strict Cauchy bound, positive counts for each interval, width at most
2^(-bits) and count one for finished intervals, and total coverage
equal to the full root count. A checkpoint with a missing positive
root count is rejected even if its hash was recomputed. Each operation
finishes one adequately isolated interval or splits one pending
interval and conserves its root count. Zero-count children are discarded.
There is no fixed step ceiling. A final complete cover produces the
ordinary portable result, which must still pass coordinator admission.
An interruption during a single algebraic operation can require its
recomputation. Prefix arithmetic and counts are replayed on each step;
the checkpoint does not serialize internal field objects. It is bound
to its lease package; a reclaimed task with a new token requires a
new checkpoint. Persistent projection-internal checkpointing is not
implemented.

## Research memory without kernel-assurance inflation

CADResearchMemory uses separate cad_research_evidence tables inside
the existing TheoremMemory SQLite database. Each record contains
the canonical problem, complete CAD or parameter-QE certificate and
an optional list of existing kernel theorem context IDs. The CAD
certificate is independently replayed at admission and every usable
read, and its context records and their transitive proof dependencies
are replayed by the existing theorem memory. Exact problem indexing
returns candidate identities only; it does not confer assurance.

```python
from remetheon.memory.theorem_memory import TheoremMemory
from remetheon.memory.cad_research_memory import CADResearchMemory

memory = TheoremMemory("research.sqlite")
research = CADResearchMemory(memory)
rid = research.admit_completed(job)
assert research.replay(rid)["assurance"] == "domain_replayed_not_kernel"
packet = research.export(rid)
# At another research database:
other = TheoremMemory("other.sqlite")
assert CADResearchMemory(other).import_packet(packet) == rid
other.close()
memory.close()
job.close()
```

Portable research packets include dependency-first theorem bundles
for optional context roots. The recipient uses portable_theorems
to bind each exact Lean goal and independently replay every recipe.
Quarantined or unavailable context invalidates a linked usable
read. Valid individual theorem imports may remain if subsequent
CAD admission fails, as in the existing portable theorem interface.
The CAD record is never inserted into theorem_record. Context links
are research dependencies, not proof premises or claims that the
Lean theorem entails the CAD formula. Actual kernel theorem admission
continues to require a separately checked Lean proof recipe. There
is no automatic CAD-to-Lean proof translation.

## Assurance and limitations

```sh
python -m unittest discover -s tests -p 'test_distributed_cad.py' -v
# From the pinned Mathlib checkout:
lake env lean /path/to/MathOS/formal/DistributedCAD.lean
```

Six regression cases cover portable task exchange, rehashed forged
results and dependencies, lease renewal and expiry, fine-grained root
coverage and restart, evidence indexing and tampering, and context
bundle replay and quarantine. Context storage tests use a simulated
kernel backend; existing theorem-memory tests cover actual pinned
kernel admission. Six scoped Lean contracts cover count conservation,
lease guards and independent evidence admission, not the actual
database protocol or complete CAD soundness. New CI must confirm
execution.

No fixed application-level root-isolation step, worker contribution,
polynomial-degree or research-record ceiling is introduced. Transfer
size, replay cost, finite memory, arithmetic complexity and lease
management remain constraints. Automated authenticated transport,
projection-internal checkpoints, stronger proof-producing CAD-to-Lean
translation and unrestricted mathematical discovery remain outstanding.
No Millennium Prize solution is claimed.
