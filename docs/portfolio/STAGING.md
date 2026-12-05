# REMETHEON staging — loopback rehearsal, not hosted deployment

This is the local staging profile for the existing unified faculty app. It
does not create a second application, start a proof worker, activate providers,
provision a host, configure TLS or enable commercial services.

## Prepare a separate staging workspace

Use a trusted POSIX machine and a private directory (0700), distinct from
live/production databases. Use explicitly initialized synthetic review and
research databases, or authorized sanitized copies. Do not copy live
credentials, private reviewer notes or unpublished proofs into CI. Review
recovery instructions in [OPERATIONAL_RECOVERY.md](OPERATIONAL_RECOVERY.md);
a recovery receipt does not authorize resuming services. Reconcile old
revocations and rotate research worker keys after restoring older state.

Install the app requirements in an isolated Python 3.11+ environment.
For a synthetic rehearsal only, initialize the review store and a local
admin using the existing app functions (password entered via getpass), and
initialize a separate empty research store using TheoremMemory. For example
from repository root, after creating the private parent directory and replacing paths:

```sh
umask 077
python - <<'PY'
from pathlib import Path
from getpass import getpass
from apps.tect_x_faculty_review.app import init_db, create_user, DEFAULT_SEED
from remetheon.memory.theorem_memory import TheoremMemory
root = Path("/absolute/private/staging")
root.mkdir(mode=0o700, exist_ok=False)
review = root / "review.sqlite"
init_db(review, DEFAULT_SEED)
create_user(review, "admin@example.invalid", "Staging admin", getpass("Staging password: "))
memory = TheoremMemory(root / "research.sqlite")
memory.close()
PY
```

Use owner-only database/sidecar permissions. Both paths must be canonical,
existing regular files, distinct, with private owner-controlled parent
directories. Keep configuration outside source control when it identifies
private paths. Copy the example configuration and substitute absolute paths;
set research_db to null for a review-only rehearsal. No host, credentials,
provider, or external deployment fields are accepted. Unset the existing
TECTX_PUBLIC_URL, TECTX_ALLOWED_HOSTS and TECTX_HTTPS_ONLY variables for this
profile. Do not expose this profile through a proxy or port forwarding.

```sh
python -m apps.tect_x_faculty_review.staging check --config /private/staging.json
python -m apps.tect_x_faculty_review.staging serve --config /private/staging.json --approve-local-staging
curl --fail http://127.0.0.1:8765/healthz/live
curl --fail http://127.0.0.1:8765/healthz/ready
```

Check is read-only; serve reuses the existing app initialization (idempotent
schema statements) and normal review writes. It requires an existing seeded
review DB, administrator and the current Scholar table. No automatic new DB
creation is intended; trusted local filesystem required (not race-proof
against same-user path replacement). Research access remains read-only by
the app. SQLite read-only connections may still need or create WAL/SHM
sidecars depending on journal mode; do not assume a physically immutable
filesystem snapshot. Readiness checks required columns/assets and a review admin/claim
existence, not every row, filesystem integrity, kernel replay, live provider,
worker health, or scientific validity.

## Service boundary

The launcher binds only 127.0.0.1, one process, no proxy headers, WebSockets,
reload, or access logs; bounded concurrency, keepalive and graceful shutdown.
The outer ASGI boundary rejects non-loopback peers, unexpected Host, proxy
headers and non-HTTP schemes. All HTTP responses are private/no-store.
Health endpoints disclose only schema/status; liveness is process response,
readiness returns 503 on a failed basic dependency check. Health does not
authorize admission, deployment or resumed research. Normal product routes
retain their existing session, role and CSRF checks. Readiness SQLite lock
timeout is 250ms per connection with a progress-handler deadline; not a global
request/OS/filesystem timeout. This is not protection against a local proxy
that strips headers, a malicious local operator, or local credential theft.
No external exposure or reverse proxy is permitted. Disabling access logs
is not comprehensive log redaction; unexpected server errors can still be
logged. Keep runtime logs private and review them before sharing.

## Hosted acceptance remains blocked

Before any authorized staging host beyond loopback: reviewed network and
TLS/host-key configuration; no direct public worker/backend port; separate
service identities, restricted egress, OIDC/MFA and project-scoped ACLs;
bounded request bodies, distributed throttling, resource and cgroup limits;
encrypted secrets/backups, retention, recovery drill, monitoring and incident
response; least-privilege CI/branch protection; actual two-host encrypted
worker exchange and exact central replay. Review provider price and hard
spend controls before any billable service. No automatic startup, remote
transport, hosted health monitoring, external endpoint, or cost is authorized.

Tab 2: run preflight, local ASGI tests and an independently operated loopback
rehearsal with isolated synthetic stores. Verify permissions, auth, wrong
Host/peer/proxy rejection, liveness vs readiness, no-store and outage recovery.
Record exact commit, runtime, test commands and findings. Verify actual
browser navigation separately. Fresh exact-main release evidence and
independent acceptance remain required. No gate closed by staging checks.


Combined project workspace: optional project_config mutually exclusive with
research_db. See [project workspace](PROJECT_WORKSPACE.md). The running catalog
is fixed; restart after reviewed configuration changes. No external access.
