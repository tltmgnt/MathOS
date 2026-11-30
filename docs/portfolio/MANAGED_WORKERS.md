# Managed distributed research exchange — local review candidate

This optional layer preserves the existing v1 signed exchange and exact
central proof admission. It adds a persistent central worker registry,
distinct key fingerprints across all generations, explicit rotation/revocation,
one outstanding lease per worker, 1–16 signed research actions, 1–600 second
lease validity, 1 MiB envelope and 32-record response limits. The inner v1
key is derived from the worker secret, identity, generation and signed budget.
The outer HMAC binds the full request and response. Workers cannot override
the signed action count through this CLI. A malicious worker can still spend
arbitrary resources on its own host; the central replay is the trust boundary.
Neither HMAC nor a worker identity establishes mathematical truth.

## Operator-managed two-host procedure (not yet executed)

Use one central trusted writer and separate worker-local SQLite stores; never
mount the central SQLite DB over the network. Stop the continuous coordinator
at a committed action boundary before issuing/importing/rotating. Provision
independent 32-byte high-entropy keys through an approved secret manager
(outside this tool), one per worker; pass the selected key in
MATHOS_WORKER_KEY as hex. Do not share keys, commit them, or pass them as
command-line arguments. The registry stores fingerprints, not raw secrets.
Use new managed worker IDs distinct from the legacy v1 IDs. Rotation/revocation
consumes outstanding v1 nonces for that identity as well.

From repository root on the central host, with an existing trusted DB and
installed pinned tools:

```sh
python -m mathos.research.managed_worker_cli --db /private/central.sqlite \
  --approve-local-operation register --worker worker-a
python -m mathos.research.managed_worker_cli --db /private/central.sqlite \
  --approve-local-operation issue --worker worker-a --job JOB_ID \
  --actions 4 --output /private/request.json
```

Transfer the request over an independently configured authenticated encrypted
channel (e.g. operator-managed SSH/SFTP with verified host keys). On the
worker, with its own existing SQLite database and pinned backend:

```sh
python -m mathos.research.managed_worker_cli --db /private/worker.sqlite \
  --approve-local-operation respond --worker worker-a \
  --request /private/request.json --output /private/response.json
```

Transfer the response back through that channel; the central operator runs:

```sh
python -m mathos.research.managed_worker_cli --db /private/central.sqlite \
  --approve-local-operation accept --worker worker-a \
  --request /private/request.json --response /private/response.json
```

Provide trusted `--lean` or `--mathlib-root` before the subcommand as
appropriate. Repeat with a different worker ID, key and independent worker
store. Use the same central DB on restart. Rotate with `rotate --worker ID`
and the new key in the environment; revoke with `revoke --worker ID`.
Historical fingerprints cannot be reused. Do not use the legacy CLI to bypass
the managed policy. Old generations and consumed leases cannot be accepted
by the managed interface. A failed central replay consumes the lease; retry
only by issuing a new lease. A crash after v1 issuance or output-file failure
can leave a lease until expiry/revocation. No automatic retries.

## Limits and acceptance

Local action caps and per-adapter timeout (20 seconds) are not global wall,
CPU, RAM, disk, network or total campaign budgets. Lease expiry is checked
at operation start, not an execution deadline. This is a trusted single-writer
operator workflow, not a concurrent server or adversarial OS sandbox.
Files use exclusive creation and 0600 on POSIX; operator-owned private
directories, encryption, quotas, clock synchronization, key provisioning,
network authentication and isolation are external prerequisites. No provider
calls, provisioning, remote transport, or spending is performed by the CLI.
An older restored DB can roll back nonce/registry state: keep workers stopped,
reconcile quarantine history, rotate all keys and discard old envelopes.

Tests cover two distinct identities, separate local stores, key reuse, rotation,
revocation, restart, expiry, signed budget, wrong worker/tampering and consumed
failure. Real pinned Lean test performs central replay of a small exact goal.
These are local tests, not two physical hosts or independent attestation.
Tab 2 must exercise two actual distinct hosts over encrypted transport, restart
both, verify isolation and resource limits, rotate/revoke, reject stale and
replayed envelopes, and reproduce the central exact kernel proof. Record host
identities without secrets, commits, evidence digests, clocks, failures and
operator approvals. Consolidation remains a prerequisite; no distributed gate
is closed by this candidate.


## Optional private mTLS transport candidate

See [private envelope transport](ENVELOPE_TRANSPORT.md) for an explicitly
approved one-shot TLS 1.3 transfer, mutual certificate trust/pins, exact
file identity and local loopback tests. The managed worker authentication
and central replay remain mandatory; no physical two-host test is claimed.
