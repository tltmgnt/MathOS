# Persistent real algebraic decomposition

This milestone extends RECURSIVE_REAL_CAD.md and PARAMETER_REAL_QE.md
with a durable projection and lifting frontier. It changes scheduling,
not the underlying mathematical projection rule or proof standard.

## Durable problem and task identity

PersistentCAD binds a SQLite database to one canonical rational
polynomial problem, formula, ordered quantifier list, precision and
optional free-coordinate prefix. Reopening with a different problem
is rejected. JSON contains only data, not executable code or pickled
algebraic objects. WAL and FULL synchronous mode support transactional
local persistence.

Each projection level is one task. The highest input level is stored
at initialization. A successful projection publishes its complete
lower level and enqueues the next projection, or the empty-path lift
when projection is finished. A lifting task is identified by its
ordered cell-index path. It reconstructs its actual algebraic prefix
by replaying the completed ancestor root covers and sign tables.
It then constructs the specialized fiber union and isolates the
roots, recording intervals, signs and degrees. Publishing a completed
fiber and inserting all its child tasks occur in the same transaction.
Completed tasks are not intentionally overwritten.

The task granularity is one projection level or one fiber stack:
an interruption inside a task can lose that task's unfinished work,
but earlier committed tasks survive. Algebraic prefix reconstruction
replays ancestor arithmetic rather than deserializing internal fields.

## Local worker coordination

Workers use separate SQLite connections to the same local database.
A transaction claims a pending task or one whose lease has expired,
assigning a unique token and deadline. Computation occurs outside the
write transaction. The publication guard checks the token, state and
strict deadline before writing evidence. Superseded or expired workers
cannot publish, including if they finish after another worker has
reclaimed the task. A caught failure releases its own claim with an
error record. A process crash leaves a lease that can be reclaimed
after its deadline.

This permits sibling fibers to be evaluated concurrently once their
parent is complete. Projection remains sequential by dependency.
The CLI's work mode consumes available tasks until none can be claimed
or its own lease is lost; it does not wait indefinitely for other
workers. The operational lease duration is adjustable. There is no
heartbeat or in-task continuation; callers must choose a duration
appropriate to the task, and may retry with a longer lease. The
default is one hour, not a mathematical search limit. The clock is
the local wall clock; shared network SQLite, distributed consensus,
and remote worker orchestration are not supported.

```python
from mathos.research.persistent_real_cad import PersistentCAD
from mathos.research import recursive_real_cad as cad

fs = [[{"powers":[0,1],"coefficient":"1"},
       {"powers":[1,0],"coefficient":"-1"}]]
phi = [[[0,"="]]]
q = ["forall","exists"]

job = PersistentCAD("research.sqlite",fs,phi,q,3)
job.step()
job.close()

job = PersistentCAD("research.sqlite",fs,phi,q,3)
while job.step()["status"] == "checkpoint_committed":
    pass
assert job.progress()["status"] == "ready_for_replay"
c = job.certificate()
assert cad.verify(fs,phi,q,3,c)
assert c["truth"]
job.close()
```

For command-line workers, put the same inputs in problem.json, with
keys polynomials, formula, quantifiers, and optional bits/free:

```sh
python -m mathos.research.persistent_real_cad research.sqlite problem.json step
python -m mathos.research.persistent_real_cad research.sqlite problem.json work --lease-seconds 7200
python -m mathos.research.persistent_real_cad research.sqlite problem.json status
python -m mathos.research.persistent_real_cad research.sqlite problem.json certificate
```

Multiple local processes may invoke work with the same problem and
database. The progress table counts known tasks only: future fibers
are not known until their parents are lifted, so the counts are not
a percentage of total mathematical work.

## Certificate admission

A drained frontier is ready_for_replay, not a theorem. The assembler
orders completed stacks by their paths, propagates leaf truth values
through the quantifiers, and reconstructs the ordinary recursive CAD
certificate. It then invokes independent projection and root-cover
replay against the original problem, including all supplied intervals
and sign tables. Incomplete or corrupted data must not be admitted.
No root-isolation search is repeated for the supplied covers, although
replay still recomputes projection and algebraic sign arithmetic.

For parameter elimination, supply free=k and k existential placeholders
at the start of the quantifier list. The projection includes derivative
closure at these levels and the final output is the existing parameter
QE certificate, with its DNF and cell strategies. This evidence can
be replayed by parameter_real_qe.verify and used by the constructive
strategy engine. No legacy certificate format changes.

This is portable mathematical evidence compatible with existing CAD
consumers, not automatic Lean theorem-memory admission. A classical
CAD correctness argument and the existing arithmetic checker remain
the assurance boundary; a SQLite completion flag is not a kernel proof.

## Verification and limitations

```sh
python -m unittest discover -s tests -p 'test_persistent_real_cad.py' -v
# In the pinned Mathlib checkout:
lake env lean /path/to/MathOS/formal/PersistentRealCAD.lean
```

Six regression cases cover reopening an existing frontier, lease expiry
and stale publication, independent sibling claims, parameter mode,
database tampering, failure release and a 24-variable constant problem.
Six scoped Lean contracts cover lease guards and abstract evidence
assembly, not SQLite transactions or end-to-end CAD correctness.
CI confirmation is required.

There is no fixed application-level number of tasks, quantifiers,
degrees or search steps. Each completed task is durable, but a single
expensive projection or fiber may still exhaust time or memory.
The scheduler does not parallelize inside a task or guarantee practical
termination on all inputs. Fine-grained isolation checkpoints, live
lease renewal, cross-host execution, automatic theorem-memory admission
and full kernel refinement remain outstanding. No Millennium Prize
solution is claimed.
