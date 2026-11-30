# Local replay request and receipt (operator-only execution)

This is an independent draft product slice on main. It does not depend on the
pending Chronicle or evidence-inspector UI. An authenticated administrator
with a valid session and CSRF header can POST
`/api/research/v1/replay-requests/{record_id}`. The response has a `request`
object, `execution_started: false`, and `operator_approval_required: true`.
Save only the request object as JSON on the trusted local host. No queue,
remote execution, browser subprocess, or automatic proof promotion exists.

On a trusted POSIX host with preinstalled pinned Lean, run from repo root:

```sh
python -m mathos.research.local_replay run --request request.json \
  --db /absolute/path/to/research.sqlite --lean /absolute/path/to/lean \
  --approve-local-replay > receipt.json
```

Use `--mathlib-root /absolute/path/to/pinned-prebuilt-mathlib` for a Mathlib
record and a trusted local lake/toolchain environment. Do not use untrusted
executables, checkouts or build artifacts. Run offline using external network
isolation if needed; this tool does not enforce a network sandbox.

The fixed policy is 120 seconds overall worker wall time, 20 seconds per
backend subprocess timeout (where the underlying adapter supports it),
32 distinct records, 256 direct edges visited, 256 KiB per record and 2 MiB
total record bodies. The supervisor kills its POSIX process group on timeout
or exit. These are operator workflow limits, not engine limits. This is not a
CPU, memory, disk, network or hostile-process sandbox; use OS isolation/quotas
and independent review before wider use. No concurrency control across
multiple operator invocations. No remote API execution is permitted.

The worker uses an SQLite read transaction and the existing theorem-memory
load, dependency resolution and verification path. Direct or transitive
quarantine and failed replay prevent a positive receipt. Receipts bind the
request and root identity, list checked record IDs and available backend
source/environment digests only on full success, and omit diagnostics and
private paths. A receipt digest is integrity metadata, not a signature,
independent attestation, freshness guarantee after later quarantine, or
semantic validation. Never treat a failure, missing backend or exhausted
budget as mathematical refutation. Do not import receipts as proof admission.
The source database is not modified.

Tests: storage/contract tests use simulated kernel checks; optional
`MATHOS_TEST_LEAN=1 python -m unittest discover -s tests -p test_local_replay.py -v`
requires a real pinned Lean installation. The existing competitive-gaps CI
runs this suite with its preinstalled pinned Lean; faculty-review CI exercises
HTTP authorization. The CLI rejects non-loopback binding when research is
configured; a proxy or alternative ASGI launcher is not covered by this guard.
The internal worker entrypoint is not a security boundary against a local user.
Fresh CI and independent assurance
remain required.
