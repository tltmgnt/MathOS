# REMETHEON local operational monitoring

Operator-only point-in-time inspection, not a persistent monitoring service.
Uses the existing private project catalog and authoritative SQLite tables.
Does not initialize schemas, mutate requests, cancel work, execute proofs,
admit records, contact providers, or expose a new HTTP endpoint.

From repository root with an initialized review DB and project catalog:

    python -m apps.tect_x_faculty_review.operations --review-db /private/review.sqlite --project-config /private/projects.json --approve-local-inspection

Exit 0: observation completed without defined alerts.
Exit 2: observed conditions require operator attention.
Exit 1: inspection unavailable. Invalid CLI arguments follow argparse.
The JSON status observed is not a healthy-service attestation.

Counts cover all stored replay states, unexpired pending requests,
expired pending rows awaiting reconciliation, running rows older than
180 seconds (or missing start times), and active rows outside current
project bindings. Expiry is measured at the report clock; stale rows
are not modified. An overdue running row does not prove a process is
alive or dead. Never abandon a request without separately confirming
its process group stopped.

Per-project metadata includes stored theorem and direct quarantine counts,
stored agenda jobs and proof-pointer counts, active managed worker key
generations, live/expired leases, duplicate live job leases and leases
without an active generation. Missing optional agenda or registry tables
are represented as null, not zero. Incomplete worker schema or failed
per-store inspection reports unavailable. Four-lease and queue ceilings
are advisory anomaly checks, not atomic quota enforcement. The worker
registry counts include historical/legacy generations in the store,
not necessarily current project-scoped credentials. A key generation is
not a worker heartbeat, and a stored proof pointer is not verification.

No account IDs, key fingerprints, seeds, worker IDs, proof IDs, paths,
request IDs, body contents or raw exceptions in reports. Project slugs
and aggregate counts remain private operational data; keep stdout and
any saved reports in approved private storage. No alert delivery, external
metrics backend, or automatic schedule is configured.

SQLite read-only mode, query_only, 250ms lock timeout and per-store
two-second progress budget. Catalog validation precedes inspection;
no hard process/filesystem wall deadline, and no atomic snapshot across
stores. SQLite WAL/SHM side effects remain possible. Trust the operator,
filesystem and clock. Correlation of separate snapshots is advisory.

Existing faculty CI tests actual separate stores, initialized queue,
no mutation of DB bytes in fixture, expiry, overdue, stale bindings,
partial registry, generic failures and secret exclusion. No new kernel
test is needed for this metadata-only inspection. Independent operational
rehearsal, external heartbeat, monitoring delivery, production identity,
isolated deployment, recovery and exact-main acceptance remain outstanding.
