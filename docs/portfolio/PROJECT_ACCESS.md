# Local project authorization — opt-in review candidate

This API extends the existing local faculty application, not a second
identity stack. Existing accounts, sessions, CSRF and roles are retained.
Project membership is independent of faculty role: an admin, editor or
reviewer has no project read access without an explicit grant. Administrators
remain trusted grant/revoke authorities and can explicitly grant themselves
access. No tenant-level administrator delegation, external identity provider,
MFA, service-account tokens or public enrollment is implemented.

## Operator setup

Use separate, existing research SQLite databases (each initialized by the
authoritative TheoremMemory), not different names for the same database.
Use owner-only files and private operator-owned directories (0700/0600)
for the review DB, research DBs and any SQLite sidecars. No hard-linked or
symlinked store; use canonical absolute paths. The review database must
already contain an admin. Use a trusted filesystem; do not run this alongside
an untrusted local process. The configuration is private operator-managed
JSON with at most 16 entries, also required to be owner-only in a private
directory with a canonical absolute path. Each ID is a lowercase slug; generate a fresh
32-character lowercase hexadecimal generation value per project, e.g.
`python -c 'import secrets; print(secrets.token_hex(16))'`. It is a binding
identifier, not a credential. Never recycle a generation for a replacement
store or roll back an old config. Copy project.example.json and substitute
actual paths and generations; use chmod 600 on the configuration. Keep
private paths out of source control.

From repository root, in the installed application environment:

```sh
python -m apps.tect_x_faculty_review.app serve --db /private/review.sqlite \
  --project-config /private/projects.json --host 127.0.0.1
```

The dedicated mode refuses --research-db and external deployment environment
options; access logging disabled for this launcher. Existing v1 research APIs
remain disabled without a legacy research DB. The old CLI and single-store
mode remain compatible. This is an API-only candidate: the existing global
research sidebar is not a project selector. Staging #542 does not yet accept
this configuration; reconcile after independent approval. Do not expose through
a reverse proxy or port forwarding. Direct alternate ASGI launchers are not
approved. No remote service is authorized.

## Versioned API

Sign in via the existing application and keep the session cookie private.
Use the server-issued CSRF header on grant/revoke; no API token or external
identity header is trusted. Base: /api/research/v2/projects.

| Method / path relative to base | Authorization |
| --- | --- |
| GET base | Signed-in; only explicitly granted configured project IDs |
| GET /{project_id}/status | Current project member |
| GET /{project_id}/history | Current project member; bounded cursor |
| GET /{project_id}/evidence | Current project member; bounded cursor |
| GET /{project_id}/evidence/{record_id} | Current project member |
| POST /{project_id}/members/{user_id}/grant | Existing admin + CSRF |
| POST /{project_id}/members/{user_id}/revoke | Existing admin + CSRF |

Grant and revoke are idempotent; use an existing local account ID. Membership
and separate access-event metadata are persisted in the review DB. No paths,
keys or raw research bodies are returned by membership APIs. The authorization
lookup is server-side per request; user ID, path or project query parameters
cannot select a store or override membership. Unknown/ungranted projects return
404 to a signed-in reader. Responses are private/no-store. Existing evidence
and history contracts retain their bounded metadata and no-fresh-replay
semantics. No project replay-plan, worker execution, record mutation, export,
or cross-project theorem admission is enabled by this API.

Membership is bound to project ID, configuration generation and current
store file identity. A replacement detected while running is refused; after
restart a changed binding requires a new grant. Revoke removes the grant
even if its binding is stale. Device/inode checks are not a cryptographic DB
identity or race-proof path isolation. An administrator restoring old configs
or databases could resurrect historical authorization; reconcile all later
revocations before resumption and use fresh generations. Existing recovery
preserves the new tables as part of the review database. Events record actor,
subject, project, binding and time, not a tamper-evident audit; no read audit
or event API is provided. In-flight requests may finish after revocation;
subsequent requests recheck membership. Previously disclosed information
cannot be recalled.

## Acceptance boundary

Real separate SQLite stores and actual sessions are exercised in the existing
faculty CI: unauthorized/unknown project rejection, explicit admin membership,
CSRF, isolation across known record IDs, ignored query path/user selectors,
revocation of an existing session, restart, changed generation/store,
permissions, duplicate stores and legacy compatibility. Kernel is simulated
only for fixture setup, not scientific verification. Require independent
security review, actual browser/API rehearsal and recovery/revocation drill.

This is a local project read-access slice, not complete tenant isolation.
The faculty curriculum and Scholar remain shared existing workflows;
the process/OS, identity DB and trusted operators are shared. Production
OIDC/MFA, account lifecycle, service identities, project-scoped write and
replay policies, tenant-specific encryption, per-tenant quotas, isolation,
security audit and hosted acceptance remain outstanding. No gate closed.
