# Project-bound managed worker operations

Local operator adapter over existing GapAgenda and ManagedWorkers.
The private catalog selects the authoritative central store. No HTTP route,
daemon, automatic scheduling, remote command or provider call.

Use a single central writer per store, stop other coordinators, and do not
use legacy managed commands to bypass this policy. A project DB must have
an initialized GapAgenda. Human membership is not worker authorization.
The local operator explicitly approves each operation.

A project ID, current generation/file binding and worker label determine
the wire identity. HMAC derives a 32-byte key from that scope and an
operator seed. Deliver only the derived secret to the worker, never the
seed. Use independent random seeds per worker/project, stored in an
approved secret manager. Managed registry stores derived fingerprints.
Binding changes select new identities and keys. Stop old workers and revoke
old credentials through the old authorized configuration before switching.
Never revert old configs or restore old registries without reconciliation
and fresh keys.

## Operation

Run from repository root with the trusted installed backend. Provide the
selected 32-byte seed in hex through MATHOS_PROJECT_WORKER_SEED; it is removed
from the CLI environment before backend execution. Never put secrets in
command arguments or logs. Each command needs --approve-local-operation.

    python -m apps.tect_x_faculty_review.project_workers register --review-db /private/review.sqlite --project-config /private/projects.json --project alpha --worker worker-a --approve-local-operation

    python -m apps.tect_x_faculty_review.project_workers credential --review-db /private/review.sqlite --project-config /private/projects.json --project alpha --worker worker-a --output /private/worker-credential.json --approve-local-operation

    python -m apps.tect_x_faculty_review.project_workers issue --review-db /private/review.sqlite --project-config /private/projects.json --project alpha --worker worker-a --job JOB_ID --actions 4 --output /private/request.json --approve-local-operation

Credential output is an exclusive 0600 secret file; the CLI requires an
owner-only canonical parent directory. Use a private directory,
secure storage and an approved secret channel, not the research envelope
transport. Set worker supervisor MATHOS_WORKER_KEY to the derived key
and --worker to the wire identity, --mode managed, separate worker DB.
Transfer request/response using separately approved encrypted transport.

    python -m apps.tect_x_faculty_review.project_workers accept --review-db /private/review.sqlite --project-config /private/projects.json --project alpha --worker worker-a --request /private/request.json --response /private/response.json --approve-local-operation

Provide --lean (absolute trusted executable) or --mathlib-root if needed.
Rotate with a new seed via rotate; revoke requires no seed. Re-export the
active derived credential after rotation. A failed output write after issue
may leave a lease. No blind retry. Failed central replay spends the lease.

## Policy and limits

Four unexpired issued managed leases per store, one per job, one per worker
(existing registry), 1–8 signed actions, 1–300 second lifetime. Prechecks
are serialized under single-writer discipline, not atomic cross-process
quotas, global compute or spend caps. Advisory scheduling cannot authorize
execution. Existing GapAgenda.request replays exact prerequisites and
ManagedWorkers.accept delegates to existing central exact replay. A local
status is not an independent signed attestation. No automatic scheduling,
service identity login or tenant isolation.

Tests exercise real separate stores with identical job IDs, scoped keys,
wrong project, duplicate leases, expiry, action/lifetime limits,
rotation/revocation, binding changes and private output. Kernel fixtures
simulated; central rejection exercises nonce consumption. Independent
actual two-host TLS/supervisor/central replay, recovery, production
isolation and resource budgets remain required. No gate closed or costs
authorized.


See [integrated project worker assurance](PROJECT_ROUNDTRIP.md) for the
single-host pinned Lean and bidirectional TLS regression candidate.
