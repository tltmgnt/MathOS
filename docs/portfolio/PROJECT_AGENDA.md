# Project research agenda (advisory projection)

This candidate stacks on the repaired #552 replay queue. Project members
can inspect the actual existing GapAgenda table through
GET /api/research/v2/projects/{project}/agenda and the Research agenda view.
No new mathematical agenda engine is introduced. No worker identity, lease,
execution or proof admission is created by the route. Unknown or ungranted
projects retain the existing denial boundary.

The snapshot reads one SQLite transaction, checks stored task content IDs,
bounds 128 jobs, 512 scheduling edges, 256 KiB per body and 2 MiB aggregate.
An absent table is explicitly uninitialized. Oversized, corrupt, missing or
cyclic dependency graphs fail closed (503), not a partial frontier.
The graph is prerequisite-first; a job is metadata-blocked if any
prerequisite chain lacks a non-quarantined stored pointer of matching
profile. This does not check the proof body, exact goal, transitive theorem
quarantine or kernel. A pointer flagged stored_unreplayed is not a proof
verdict. Unblocked jobs without such a pointer form an advisory list ordered
by stored attempts then sequence. Quarantined/missing pointers are candidates
for review, not permission to reuse the withdrawn proof. Sequence and attempts
are strings to preserve SQLite integer precision in browsers.

Actual execution must use the existing local operator-managed GapAgenda
request/managed worker issue path, which replays exact prerequisites. This
API cannot invoke that path. Project-scoped worker identity and write
authorization, scheduling quotas and receipts, independent kernel acceptance,
actual multi-host operation and production isolation remain outstanding.
The snapshot has bounded result sizes, not an absolute SQLite wall/CPU
sandbox. It exposes metadata only, not formal graph/recipe bodies.

CI extends real membership and SQLite tests with missing table, cross-project
denial, metadata-blocked dependencies, pointer and direct quarantine state,
corruption/budget rejection and no replay/request invocation. Fixture pointer
is not a proof acceptance. No independent review or new release gate closure.


Separate [project worker adapter](PROJECT_WORKERS.md) candidate; advisory metadata never grants execution authority.
