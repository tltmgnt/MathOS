# REMETHEON local recovery and release governance

Local operator runbook; not an approved production recovery service.

## Backup and recovery

Use a trusted POSIX host, private operator-owned directory, encrypted volume
and sufficient disk space. Backups contain password hashes, session and
invitation records, unpublished mathematics and personal data. Never commit,
upload, email, or share them with reviewers. Stop both writers for a coordinated
checkpoint; the CLI backs up one SQLite database at a time. SQLite's backup API
captures committed WAL data, not merely the main database file.

From repository root, with explicit operator approval:

```sh
python -m mathos.research.operational_recovery backup --kind review \
  --source /private/review.sqlite --bundle /private/review-backup \
  --approve-local-backup
python -m mathos.research.operational_recovery restore --kind review \
  --bundle /private/review-backup --destination /private/review-restored.sqlite \
  --approve-local-restore
```

Repeat for `--kind research` with a separate bundle and destination. The
bundle directory is created exclusively (0700); data and manifest files
are created exclusively (0600). Integrity and foreign-key checks run on
backup and restore; hash and byte size are verified before acceptance.
Restore never overwrites a destination or accepts existing SQLite sidecars.
Review restore revokes sessions and unused invitations to avoid resurrecting
old authentication state. Users must sign in again and invitations must be
reissued. User, claim, review, decision and optional Scholar records remain.
Research restore preserves the backup bytes, including quarantine records;
mathematical replay is separate and required before a proof claim.

**Do not resume services solely because a restore receipt is successful.**
A restored snapshot can roll back later quarantines, account/password changes,
review withdrawals, and consumed worker nonces. Independently reconcile all
post-snapshot revocations and quarantine/withdrawal history before use. Keep
research workers stopped; revoke/rotate all old worker signing keys and discard
outstanding pre-restore envelopes before issuing new tasks. The restored file
intentionally preserves research bytes, so it cannot itself invalidate old
worker credentials. For review recovery, reconcile account removal/password
changes and reset credentials as necessary. If the later history is unavailable,
keep the recovered system isolated and unresolved. Receipts explicitly report
that resumption is not authorized.

A manifest digest is not a signature or protection against a malicious
operator. The backup is unencrypted by this utility; use separately managed
encrypted storage, retention, permissions and off-host encrypted copies as
authorized. The backup callback has a 120-second deadline; filesystem I/O,
integrity scans and restore are not globally time/memory/disk bounded. No
scheduled backups, remote transfer, production RPO/RTO, or atomic two-DB
checkpoint are claimed. Use a separate empty destination; stop services,
verify recovery on loopback, then explicitly select the recovered path.
Keep the original code and DB pair until independently accepted; do not
automatically swap or delete data.

## Release governance — proposed, not applied

Observed main unprotected and repository rulesets empty. Operator must review
effective repository access, plan entitlements and actual check names before
changing settings. Require pull requests, attributable independent review,
dismiss stale approvals, prohibit force pushes/deletion and restrict bypass;
require reviewed exact-head tests appropriate to every changed scope. Do not
make path-filtered checks unconditionally required without designing a reliable
always-reporting gate (otherwise unrelated PRs may be blocked). Use least-
privilege workflow tokens, protected credentials and reviewed action pins.
No protection or ruleset settings are changed by this PR.

PR #533 at 38d16987476a29a91e44688df18f089e7ffecf56 had 18/19 successful
reported CI runs, pinned Mathlib queued, no independent review receipt.
Existing release_evidence.py remains authoritative for its five exact-main
workflows and four fixed PRs. Mathlib and competitive-gaps exact-main runs
were absent at baseline e2b3eedfb7591202ade2c807f4493c010c54ce9b; PR CI
does not substitute. Obtain operator approval before dispatching expensive
workflows or provisioning services. No gate is closed by this runbook.

## Tab 2 acceptance

Review exact candidate code, run real SQLite recovery tests, verify permissions,
WAL snapshot, credential revocation, no overwrite, tamper/schema rejection,
byte preservation and quarantine. Test independent backup on the accepted
combined product using synthetic review/learner state. Verify recovery time
and data loss against agreed RPO/RTO on representative storage. Threat-model
trusted filesystem, process permissions, backup encryption, retention,
secret rotation, rollback and recovery procedure. External hosted security,
OIDC/MFA, distributed rate limits and OS execution sandboxing remain open.
