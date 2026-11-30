# Project workspace and combined local staging

Combined main-based review candidate retaining #546 and #542 ancestry.
#542 merged during development; main also includes #541 research synchronization.
No independent acceptance is established by this integration. All reported
source CI passed at the audit: #542 13/13, #544 16/16, #546 13/13. No gate
promotion or external deployment. #544 remains separate.

The existing authenticated navigation exposes Project Research & Chronicle
only in project mode. The page lives outside the public static directory;
the browser calls the existing project API. It displays permitted project
IDs, real inventory counts, bounded history, evidence records and direct
dependency navigation. There is no replay request or execution action.
All dynamic values use text nodes. Selection and authorization state are
memory-only; no local/session storage. Independent research/roster request generations and abort signals
prevent old requests from rendering after switching; session identity and
CSRF are rechecked before rendering. Visibility refresh clears cached
panels; previously disclosed information cannot be recalled. This is not
a continuous revocation channel. The server rechecks membership per request.

Administrator-only roster endpoints list configured project IDs and bounded
account pages with name, role, string ID and current/stale/absent membership.
They do not expose store paths, bindings, email, or research content. Admin
grant/revoke uses existing CSRF-protected endpoints with explicit browser
confirmation. Admin membership remains separate from administrative authority.

The combined staging profile accepts an optional project_config absolute
path (private catalog), mutually exclusive with research_db. Existing v1
staging configs remain accepted. Example: set research_db to null and add
"project_config": "/absolute/private/projects.json" in staging.example.json.
Use the existing check/serve commands with explicit local approval. Preflight
validates each configured store; readiness compares current bindings against
startup and reports 503 on change. The running catalog remains fixed until
restart; readiness is advisory, not a global request shutdown. Stop service
before changing catalogs, reconcile grants and restart. No hot reload.
The loopback peer/Host boundary and no-store policy are retained.

CI adds actual session/API and staging ASGI integration checks plus Node
syntax and isolated request-lane regression checks. No real browser automation, actual socket rehearsal, production
OIDC/MFA, account lifecycle, service tokens, project-scoped execution or
tenant isolation is asserted. Independent review must test browser project
switching, session replacement, revoke/refresh, stale async responses,
keyboard navigation and accessibility, as well as separate-store recovery.


A separate stacked candidate adds an operator-controlled [project replay queue](PROJECT_REPLAY.md).
The browser remains read-only for mathematical operations; API submission does not execute.
