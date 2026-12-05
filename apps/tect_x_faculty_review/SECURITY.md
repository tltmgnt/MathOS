# Security, privacy, and hosting boundaries

## Deployment status

This is a **local/offline-first prototype**, not a professionally security-audited SaaS service. The default application binds to **127.0.0.1**. Running it does not grant remote access to professors or other collaborators. No invitations, emails or profile claims are issued without an administrator action.

## Built-in controls

- PBKDF2-HMAC-SHA256 password hashes with random salts (450,000 iterations); passwords never included in exports.
- Unpredictable 36-byte URL-safe session tokens hashed at rest; HttpOnly, SameSite=Strict cookies with 12-hour sessions; secure-cookie mode for HTTPS deployments.
- One-time 36-byte invitation tokens hashed at rest and expired after a configurable 1–30 days; invitation URLs are sensitive secrets.
- CSRF token required for authenticated state-changing HTTP requests; role and assignment permission checks enforced on the server.
- Distinct independent reviewer approvals and human administrator adjudication; no self-review or self-adjudication.
- Review visibility blinded until the independent reviewer has submitted their own assessment.
- Pydantic length checks; user-supplied strings rendered as escaped text in the frontend.
- File download requires login; exports are administrator-only.
- Simple per-email/per-IP in-memory login throttling, suitable **only for a single local process**, not a distributed security perimeter.

## Limitations and mandatory controls before external faculty access

This app does **not** have federated university SSO, MFA, identity verification, legal privacy notices, production key management, revocation dashboards, backup/restore automation, high-availability storage, formal external penetration testing, email invitation delivery, or distributed rate limiting. Application audit events are not tamper-evident against a database administrator.

Before allowing access from outside localhost, at minimum:

1. Obtain explicit consent from the collaborator and confirm the person's identity through an independent channel. Never imply Professor Tao or any faculty member is involved without their affirmative agreement.
2. Deploy behind a maintained HTTPS reverse proxy with a trusted hostname and valid certificate; use `TECTX_HTTPS_ONLY=1`. Do not expose plain HTTP review sessions to the public internet. Configure secure firewall and access controls (VPN/institutional gateway recommended).
3. Use unique administrator passwords and private invitation links, institutional identity management/MFA if possible, and dedicated managed secrets. Do **not** commit SQLite databases, credentials, invitation tokens, personal correspondence or reviewer notes.
4. Add explicit academic-conflict-of-interest and independence disclosures before treating reviews as a journal-level peer review.
5. Establish encrypted backups, deletion/access/export policy, retention limits, and reviewer permission withdrawal. Tell participants where their data is hosted.
6. Conduct a qualified application security review before Internet exposure. For a production system, replace the demonstration identity stack with a maintained OIDC/SSO integration and move audit records into tamper-evident storage.
7. Verify source-grounded mathematical claims against the **original Word equations**, since plaintext excerpts can omit native OMML equations.

### Network bind safeguard

The local CLI refuses `--host 0.0.0.0` unless `TECTX_HTTPS_ONLY=1` is set; this only toggles the secure cookie bit. **It does not provide TLS itself**. The reverse proxy and domain configuration must be independently implemented and tested.

## Evidence and editorial boundaries

- Editorial status `teaching_approved` is **not** `theorem_proved` or journal-certified peer review.
- The Riemann hypothesis, Birch–Swinnerton-Dyer, and infinite 2-Selmer theorem remain outside the platform's certification authority.
- Exported review notes are not guaranteed anonymous. A reviewer may include their own name, institutions, details of unpublished mathematics, or identifiers in free-text fields.
- The user-supplied source DOCX is bundled for invited reviewer access; do not grant access to anyone without permission.

## Optional research inventory integration

`--research-db` is an operator-selected path, disabled by default. The versioned
status endpoint requires an active administrator session; reviewer accounts are
not authorized. It uses the existing read-only SQLite snapshot, never a
request-selected database, and returns private/no-store responses including
errors. It exposes aggregate counts only; missing tables are not initialized and
no fresh proof replay is implied. Keep both databases private and run from the
repository root. This does not provide tenant isolation or hosted authentication;
no public exposure is authorized by this addition.


The Chronicle preview reads only the existing coordinator event journal, with
administrator authorization, bounded cursor pages and private/no-store
responses. It does not expose claim bodies or proof terms. Historical labels
and root references are not freshly replayed or attested. The UI inserts
stored fields as text. The CLI refuses non-loopback binding with a configured
research DB; this is not a substitute for network isolation and no reverse
proxy or external deployment is authorized. Browser-level security and
resource-exhaustion review remain required.


## Local recovery candidate

See [local recovery runbook](../../docs/portfolio/OPERATIONAL_RECOVERY.md).
The operator-only utility creates private SQLite snapshots, checks integrity
and restores to a new path, revoking old sessions and unused invitations
for review databases. It is not encrypted backup automation, a production
recovery drill, or authorization to expose the service. Independent testing
and operator-managed encrypted storage/retention remain required.

Combined candidate: research inventory/history/evidence and replay request
creation require administrator authorization. Replay creation additionally
requires CSRF; no HTTP handler runs a mathematical subprocess. Scholar is
session-bound, revision-aware self-study and not part of the faculty audit
export. The optional research database requires loopback CLI binding.
No public exposure, reverse proxy or alternate ASGI launcher is authorized;
browser, privacy, OS isolation and independent security review remain open.


## Dedicated local staging profile

See [staging runbook](../../docs/portfolio/STAGING.md). The separate approved
launcher is fixed to loopback, refuses external environment configuration,
requires private existing databases, rejects unexpected peer/Host/proxy
headers, disables access logs and supplies minimal live/ready probes.
It does not authorize or implement an external hosted deployment. Existing
application and CLI compatibility is preserved. Independent security review,
production identity, isolation, TLS and recovery remain required.


## Optional project-scoped research reads

See [project authorization](../../docs/portfolio/PROJECT_ACCESS.md). Separate
operator-configured stores and explicit membership grants, current-session
checks, admin+CSRF grant/revoke, no implicit administrator read access,
local-only CLI, and separate membership-event metadata. The legacy single-store
mode is mutually exclusive. Project replay requires local operator approval. The shared process and
identity database rely on trusted operators.

The [project workspace](../../docs/portfolio/PROJECT_WORKSPACE.md) uses
session-bound API reads and admin+CSRF membership changes.


## Project replay queue candidate

See [local project replay](../../docs/portfolio/PROJECT_REPLAY.md). A pending
request is not execution authority. Local operator approval, current grant
sequence, project binding, one running request and existing bounded replay
are required. No HTTP execution, remote worker assignment or proof admission.


See [project worker operations](../../docs/portfolio/PROJECT_WORKERS.md) for the operator-only scoped worker candidate; no HTTP execution or production service identity.


See [local operational monitoring](../../docs/portfolio/OPERATIONS_MONITOR.md).
Operator-only aggregate inspection; no public endpoint or automatic remediation.


See [local account lifecycle](../../docs/portfolio/ACCOUNT_LIFECYCLE.md).
Stop all writers before explicitly approved account changes. No remote
password reset or production identity provider is enabled.


See [federation preparation](../../docs/portfolio/FEDERATION_POLICY.md).
Offline binding records are not authenticated identities; no external login
route or MFA enforcement is enabled.


See [unwired OIDC core](../../docs/portfolio/OIDC_CORE.md). Only a trusted
caller can supply an exchange transport. No public login route or session issuance.
