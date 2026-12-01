# Local account lifecycle — review candidate

An additive local operator CLI for the existing password/session system.
The application initializes a separate account_disabled table. Existing
users are enabled unless explicitly disabled. Existing role, curriculum,
review, theorem, and historical participation records are retained. Disabled
accounts cannot log in, authenticate a session, receive a new project grant,
or satisfy project membership. No remote administrative route is added.

Use the current application version to initialize/migrate an existing review
DB, then stop the app, all project replay processes and other DB writers.
Verify a recoverable private backup and reconcile any outstanding workers.
Use canonical existing owner-only review DB and directory. The confirmation
flag is an operator assertion, not process detection. Run from repository root:

    python -m apps.tect_x_faculty_review.account_lifecycle disable --db /private/review.sqlite --user-id 42 --confirm-services-stopped --approve-local-operation

Other actions: reactivate, reset-password, revoke-sessions. Password changes
prompt twice using getpass; no command-line password or reset-token email.
Reset/reactivate require a different password (12–512 characters).
Disable cannot remove the last enabled administrator; reactivate is explicit
and requires a new password. No role changes or user deletion.

All actions revoke all sessions for the target account. Disable, reset and
reactivation also invalidate unused invitations issued by or targeting that
account, remove current project memberships, and invalidate pending replay
requests. Restore access only by explicit new grants. Prior grant history is
retained; a separate ACCOUNT_LIFECYCLE event records the operator action and
aggregate removals with null application actor (not a fictitious identity).
Running replay rows are not automatically abandoned or terminated. Session-only
revocation intentionally retains memberships and pending requests. No worker
key rotation, automatic process kill, or historical review withdrawal is
performed. Reconcile those separately if required. Never assume a disabled
reviewer invalidates past scientific reviews.

Local operator and private filesystem are trusted. Existing in-flight
requests are not transactionally cancelled; stop all services before use.
Do not run older app code after disabling users; it lacks the new enforcement.
Reconcile post-backup disabled accounts, grants, invitations and password resets
before restoring access, revoke sessions and rotate affected worker keys.
No OIDC/MFA, SSO, remote service accounts, production auth, or public hosting.
Tests exercise actual application sessions, last-admin protection, revoked
grants, pending queue invalidation, reset/reactivate and secret-free audit.
Independent security and recovery acceptance remain outstanding.
