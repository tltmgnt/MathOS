# Worker execution supervision — local candidate

A Linux-only, operator-approved wrapper around the existing signed worker
exchange. It does not run a central acceptance command. Legacy mode works
with the main baseline. Managed mode is optional and requires the proposed
managed worker module from #538 to be separately accepted and reconciled;
it must not be used as evidence that #538 is integrated.

## Local run

Use a trusted installed Python/Lean/Mathlib environment, a dedicated private
worker DB, and a signed request delivered through an approved encrypted
transport. Use an existing independent worker key in MATHOS_WORKER_KEY (32
random bytes in hex), never a command-line secret.

```sh
python -m mathos.research.worker_supervisor run --mode legacy \
  --worker worker-a --db /private/worker.sqlite \
  --request /private/request.json --output /private/response.json \
  --actions 4 --approve-local-execution
```

Managed mode uses `--mode managed` and omits `--actions`; the signed request
supplies the budget. Without the managed module it reports unavailable.
Do not use legacy mode to bypass managed policy. No arbitrary executable
or shell command is accepted by this public CLI. Provide trusted preinstalled
`--lean` or `--mathlib-root` if required. Run from repository root.

The authenticated request is copied into a private temporary directory.
The child applies Linux per-process resource limits before opening the worker
DB and launches only existing worker logic. The key is removed from the
child's environment before invoking Lean. Child output and diagnostics are
not printed. On completion, the parent checks response authentication,
request/worker/nonce binding and current request expiry before publishing
a private exclusive file. Central proof admission still requires the
existing authoritative central replay command.

| Policy | Limit |
| --- | --- |
| Child process group elapsed | 120 seconds |
| CPU per process | 60 seconds |
| Address space per process | 4 GiB |
| Individual file size per process | 16 MiB |
| Open files per process | 128 |
| Core dump | disabled |
| Backend timeout where supported | 20 seconds |
| Request and response | 1 MiB each |
| Research actions | 1–16 |

These are ceilings; already stricter soft/hard rlimits are retained. The
supervisor kills the original process group on success, failure, timeout
or interactive interruption, then reaps the child. CLI SIGTERM requests
also interrupt supervised waiting; an interruption before child launch may
exit without telemetry. It does not prevent
descendants escaping the group or cumulative resource use across processes.
A supervisor crash/SIGKILL may leave workers alive. Disk/network quotas,
cgroups, job isolation, UID separation, trusted filesystem, process supervisor
restart/cleanup, encrypted transport, and whole-host resource budgets remain
external prerequisites. Worker DB writes can be partially committed before a
timeout; use a dedicated scratch/worker DB and do not treat it as central
authority. This is not an adversarial-code sandbox. No service, provisioned
host, provider request, or expenditure is implied.

## Operational telemetry

Standard output is one bounded JSON outcome: schema, status, mode, elapsed
milliseconds, input-file hash, selected action budget and policy. No raw
key, user identity, DB path, proof body, task text, subprocess log or worker
identifier. A hash can still correlate private jobs; keep receipts private.
Successful response generation is not central admission. Timeout, interruption,
failure, expiry and unresolved outcomes are not negative mathematical results.
No periodic heartbeat, remote monitoring, cumulative metrics store, uptime
or alerting integration is provided. Operators can collect receipts privately;
there is no automatic upload.

## Independent acceptance

Existing competitive-gaps CI adds actual subprocess tests for process-group
cleanup, rlimits, fail-closed exit status, operator approval, output collision
and sanitized receipts, plus optional real Lean worker/central replay on
separate local SQLite stores. These are not actual multi-host tests.
Reconcile #533/#535/#538 first; verify Linux controls on representative hosts,
host identity and encrypted channel, cgroups/network isolation, worker
restart and orphan cleanup, timeout, key rotation and exact central replay.
Verify no secrets are logged and no failed attempts are promoted.
