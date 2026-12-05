# Project replay queue — local operator candidate

Stacked on the exact #549 combined workspace head. Project membership and
the existing read-only local replay implementation are reused. No web request
starts a process, no remote worker is assigned, and no proof is admitted.
No new provider, execution engine or mathematical acceptance rule.

## Submit and inspect

Sign in as a current project member. Use the existing session and CSRF header.

- POST /api/research/v2/projects/{project}/replay-requests/{record_id}
  creates a server-side plan for the exact stored root; HTTP 202, no execution.
- GET /api/research/v2/projects/{project}/replay-requests lists your current
  grant's requests (25 per page, ID cursor, not chronological).
- GET /api/research/v2/projects/{project}/replay-requests/{id} shows your
  request and any completed local receipt.
- POST /api/research/v2/projects/{project}/replay-requests/{id}/cancel
  cancels your pending request with CSRF; cannot cancel a running process.

Queue IDs are random 256-bit identifiers, not credentials. No client-supplied
path, plan, budget, user ID or backend is used. One pending/running request
per requester and project, at most 16 pending globally in the review store.
Pending requests expire after 900 seconds. A single running request per
review DB is enforced by SQLite. Operator selects a specific queue ID;
there is no automatic execution loop. Queue history is retained, with no
automated retention policy; a trusted operator must manage disk space.
Grant changes invalidate pending requests immediately. Revocation/regrant
invalidates older grant sequence, even for the same user
and store. Store generation/binding is checked when starting and finishing;
readers cannot inspect another user's requests, even as an admin without
that original grant. API responses retain private/no-store behavior.

## Approved local execution

Use the same canonical private review DB and project catalog as the app,
trusted pinned installed backend, private execution environment, and an
operator-authorized queue ID. From the repository root:

```sh
python -m apps.tect_x_faculty_review.project_replay run \
  --review-db /private/review.sqlite --project-config /private/projects.json \
  --request-id REQUEST_ID --lean /absolute/path/to/lean --approve-local-replay
```

For Mathlib profile use the trusted pinned prebuilt --mathlib-root.
Existing local_replay.run_bounded performs read-only exact replay with its
120-second wall and 20-second backend budgets, transitive record/edge/byte
limits. It is not a whole-host sandbox or provider spend cap.
The queue claims before execution, never reopens an attempted request,
and persists a content-addressed project receipt wrapping the local result.
Finished means the runner returned a receipt, not necessarily a proof.
An unavailable or rejected result is not a mathematical disproof.
The local receipt is not an independent signed attestation. Recheck current
authorization and catalog binding before publishing; a revocation during
execution invalidates publication but does not interrupt the running process.

If the operator process crashes, a running row can remain. Verify that
all associated processes are stopped before explicitly marking it abandoned:

```sh
python -m apps.tect_x_faculty_review.project_replay abandon \
  --review-db /private/review.sqlite --project-config /private/projects.json \
  --request-id REQUEST_ID --confirm-process-stopped
```

This does not kill processes; never use it to bypass the single-running rule.
No automatic retries. Stop services/operators before changing catalogs or
restoring any DB; reconcile later membership withdrawals and quarantine,
discard old pending/running requests and use fresh generations before
resuming. Same-user filesystem races and in-place database rollback are
outside this local trusted-operator model. Do not expose through a proxy.

## Acceptance

Existing faculty CI adds actual session and DB tests of project scope,
CSRF, owner-only receipts, cancellation, explicit approval, one active
request, expiry, store/generation changes, revoke/regrant and revocation
during execution. Most queue tests mock the execution adapter; an actual local subprocess
negative control runs without a configured Lean backend and must report
unavailable. Existing local replay tests separately cover pinned Lean. Independently run a real
project request from HTTP through operator execution to receipt, check
all provenance and failures, and rehearse crash/recovery. No new scientific
or distributed/hosted gate is closed. Project agenda/worker assignment,
browser queue controls, production identity and isolated execution remain
outstanding.
