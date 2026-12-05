# Parallel continuous mathematical research

This layer builds on #367. A durable leased SQLite queue coordinates
independent local research processes. Workers use isolated persistent
scratch theorem stores; a single trusted central verifier admits their
candidate theorem streams to a shared theorem library only after fresh
kernel replay.

## Running local workers

Create a closed UMIR goal in goal.json, for example:

```json
{"nodes":[{"op":"nat","value":123},{"op":"eq","left":0,"right":0}],"root":1}
```

Run these commands from the repository root. The workers and verifier
may run concurrently in separate terminals:

```sh
python -m remetheon.memory.research_cli --queue queue.sqlite submit goal.json --method adaptive --work-budget 8
python -m remetheon.memory.research_cli --queue queue.sqlite submit goal.json --method tactic:reflexivity
python -m remetheon.memory.research_cli --queue queue.sqlite worker --name worker-a --memory worker-a.sqlite --watch
python -m remetheon.memory.research_cli --queue queue.sqlite worker --name worker-b --memory worker-b.sqlite --watch
python -m remetheon.memory.research_cli --queue queue.sqlite verify --memory central.sqlite --watch
```

Use the returned task identifier with:

```sh
python -m remetheon.memory.research_cli --queue queue.sqlite status TASK_ID --memory central.sqlite
python -m remetheon.memory.research_cli --queue queue.sqlite retry TASK_ID
```

Stop watch processes with Ctrl+C. Without --watch they exit when no work
is ready. Submit additional goals as needed. Exact same task submissions
deduplicate; separate method or budget options create competing tasks.
For Mathlib use the pinned profile and pass --mathlib-root on worker,
verifier and status commands. Each worker must own a different scratch
database, and the central verifier must be its sole writer. SQLite WAL
requires a local filesystem with reliable file locking, not a network share.

## Leases, recovery and knowledge exchange

Claims are serialized short queue transactions, with a unique lease token
and deadline. An expired lease can be reclaimed; stale workers cannot
append or publish results. Execution is at least once, not exactly once.
The optional lease duration and proof timeout are independent; choose a
lease long enough for the complete attempt and export, or renew it from
a separate caller-managed connection. The CLI does not automatically
renew leases. Crash recovery preserves queue state and committed scratch
agenda steps, but resuming that scratch progress requires the same worker
database. A retried adaptive or recursive task continues its existing
agenda; an exhausted agenda needs an explicit research-session refresh
or a new scratch database to explore again.

A worker can compute from a data-only task envelope using compute_task
and export dependency-first theorem records. External transports may
carry that envelope and the result stream to the coordinator's report
API. No network service, authentication or remote worker provisioning
is bundled. The central verifier imports every record through
TheoremMemory.admit, checks all dependencies and binds the root to the
exact submitted goal. A content digest is not a proof or authentication.
Import can retain individually verified intermediate records even if a
later record is rejected. Queue staging stores one record per row;
proof graphs themselves are still materialized and replay can be expensive.
Workers can explicitly exchange verified theorem streams through the
portable import/export API; automatic live replication and shared
adaptive histories are not implemented.

Status without central memory reports awaiting_replay rather than a usable
proof. With central memory it performs fresh replay; a quarantined proof
or dependency invalidates usable status. Worker exhaustion, rejected
candidates and unavailable verification never establish falsity.

## Tests and boundaries

```sh
python -m unittest discover -s tests -p 'test_parallel_research.py' -v
MATHOS_TEST_LEAN=1 python -m unittest discover -s tests -p 'test_parallel_research.py' -v
```

Queue/storage tests simulate proof replay to exercise 80 concurrent
claims, restart, fencing, dependency ordering, deferral and tampering.
The separate kernel test exercises actual worker/central replay and
rejection of a correctly hashed but invalid proof. CI must confirm execution.

No fixed application-level task, worker or round count is imposed.
Actual disk, CPU, kernel and lease constraints remain. This is a
single-host multi-process coordinator with portable remote-exchange
interfaces, not an implemented multi-host cluster, distributed consensus,
or proof-search performance claim. No mathematical novelty or Millennium
Prize solution is asserted.
