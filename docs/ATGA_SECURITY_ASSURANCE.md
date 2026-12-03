# ATGA-R 10 — Security and release assurance register

Disposition: HOLD. This is an engineering threat model, not an independent audit.
No operational use, distribution, release or deployment is approved.

## Trust boundaries

The reviewed source, trusted Python/Git runtime, host kernel, Bubblewrap,
validation scripts, upstream pins, operator, reviewer keys and external
checkpoint storage are separate trust assumptions. Candidate code, imported
reports, diagnostic text and model suggestions are untrusted inputs.
Do not run experiments on production systems or with production secrets.

| Threat | Existing control | Residual acceptance requirement |
| --- | --- | --- |
| Stale or replaced source | Commit/tree binding; source and module fingerprints | Independently reviewed build/runtime provenance, SHA-256 supply-chain manifests |
| Unsafe generated patch | Exact campaign approval; bounded literal replacement; immutable staging | Native feature acceptance and independent patch review |
| Sandbox escape or exhaustion | Required Bubblewrap probe; read-only source; scoped per-process limits | External hostile workload evaluation and aggregate cgroup quotas, kernel/runtime review |
| Malicious validation scripts | Exact reviewed manifest; regression and security gates | Independently trusted tests and separation from candidate author |
| Forged or replayed reviews | Dual distinct HMAC keys, release binding, trusted revocations | Independently verified reviewer identity, public-key signatures, protected append-only revocation |
| Rehashed fake checkpoint | External retained digest; successor content and parent checks | Authenticated execution provenance, protected checkpoint storage |
| Misleading dashboard | Read-only projection, inert rendering, CSP, patch redaction by default | Browser/accessibility/privacy assessment and export handling |
| CI bypass | Current main subject, exact run attempt, mandatory job and step checks | Branch protection, immutable CI dependency pins, independent runner and artifact attestation |
| Dependency compromise | Pinned upstream commit and module Git blob IDs | SBOM, dependency and license review, trusted release provenance |
| Untrusted model advice | Separate opt-in advisory bridge, fixed category prompts, per-provider credentials, no calls by repair loop | Independent live compatibility, billing, data egress, local daemon and reviewer assessment |

## Release audit

The release auditor checks a clean local checkout, benchmark summary against
an independently retained expected digest, and optionally public GitHub
metadata for the exact current main commit and tree. All three ATGA workflows
must have completed successful main push or main dispatch runs. Each required
job and named validation step must succeed at the selected run attempt.
PR merge runs are not main release evidence. Public metadata can be
unavailable or rate-limited; such checks remain open.

GitHub metadata observations are not proof of runner integrity. The supplied
benchmark digest is not automatically bound to a CI artifact; retain and
review it independently. The auditor cannot self-close the external gates.
Trust the independently reviewed auditor checkout and run it outside
untrusted candidate execution; no operational signing keys are generated.
The JSON checksum is not a signature or approval.

Example offline inventory:
```sh
python -m remetheon.research.atga_release /path/to/clean-source --output /private/release-audit.json
```

For live observations, supply a JSON object with distinct numeric run IDs
for integration, execution and benchmark, and the independently reviewed
benchmark packet and digest:
```sh
python -m remetheon.research.atga_release /path/to/clean-main --benchmark /private/atga-benchmark.json --expected-benchmark-sha256 REVIEWED_DIGEST --runs /private/run-ids.json --allow-live-public-ci --output /private/release-audit.json
```

No credentials are sent and requests are limited to fixed public repository
metadata endpoints. An audit can be generated while gates remain open.
A zero CLI exit indicates report creation, not release acceptance.

## Independent acceptance register

All seven external requirements remain open until handled by a separate
independent approval process:

1. Runner and artifact provenance plus aggregate isolation.
2. Independent security assessment, findings and remediation.
3. Reviewer identity, asymmetric authentication, custody and revocation.
4. Actual native MathOS interface acceptance on the exact release.
5. Independent browser, accessibility and privacy assessment.
6. TopoRepair operational acceptance and supply-chain/license review.
7. Explicit maintainer release approval.

No synthetic fixture, self-issued receipt, benchmark result or successful
GitHub job alone can establish any of these. No operational permission or
publication authorization is ever returned by this module.

## Native browser evidence

The engineering register additionally requires a separately retained
native-browser report digest for the exact source subject. Use
--browser-report and --expected-browser-sha256 alongside the benchmark
and exact-main CI inputs. The benchmark workflow must also have a
successful native-browser job with the named installation, harness and
browser benchmark steps. This checks report consistency and public CI
metadata only. Automated Chromium checks of a synthesized deterministic
workspace candidate do not close independent browser, accessibility,
security or native acceptance requirements. All seven external
requirements remain open; release remains HOLD.

## ATGA-R 16 — asymmetric release-readiness assessment

The atga_production verifier consolidates the six engineering observations,
seven external requirements and ten interface gates. The earlier HMAC
review protocol remains a development/replanning mechanism and is not a
production signing authority. The new verifier requires independently
retained policy identity, role-scoped Ed25519 public keys and signed
review statements bound to the exact subject and engineering audit digest.
It never creates operational signing keys or issues approval itself.

Run the verifier from a separately reviewed trusted checkout with a
reviewed OpenSSL executable at /usr/bin/openssl. The subject is a separate,
clean checkout. All evidence and policy inputs must be outside it. An
offline inventory needs no keys and leaves missing observations open:

```sh
python -m remetheon.research.atga_production /path/to/subject --output /private/production-assessment.json
```

For the full assessment, independently retain the current public policy
digest, benchmark and browser report digests, and exact main workflow IDs.
Supply --benchmark, --benchmark-sha256, --browser, --browser-sha256,
--runs, --allow-live-public-ci, --policy, --policy-sha256, --receipts,
--artifacts and a new --output path. First obtain the exact engineering
audit digest from the embedded audit (or the standalone release auditor
using identical inputs). If the audit changes, re-review and sign again.

Public policy schema mathos.atga-public-trust/1 has exactly schema,
reviewers, revoked, issued_at, expires_at. reviewers maps each of the
seven EXTERNAL roles in atga_release to a distinct id and public_key
(raw 32-byte Ed25519 key encoded in 64 lowercase hexadecimal characters).
revoked contains statement SHA-256 identities. The trusted policy digest
is ex.fingerprint(policy), obtained through a separate protected channel,
not merely computed from an untrusted submitted policy. Policy validity
is at most 30 days, using UTC timestamps YYYY-MM-DDTHH:MM:SSZ. Any policy
change invalidates receipts tied to the previous digest; a fresh policy
and receipts must be distributed by the independent trust authority.

The receipts JSON array contains statement and signatures objects. Each
statement has exactly schema (mathos.atga-production-review/1), requirement,
subject (commit/tree), audit_digest, policy_digest, decision (accept),
issued_at, expires_at, criteria and artifacts. An external requirement
uses its own name as the criterion key. Interface requirements use
interface:GATE and the exact criterion keys in atga_acceptance.CRITERIA.
Each criterion maps to a nonempty list of relative evidence paths;
artifacts maps precisely those paths to SHA-256 digests. Statements are
limited to the policy validity interval and 30 days. An external
requirement requires its designated role signature; each interface
requirement requires native_acceptance and security_review signatures.

The signer independently reviews the actual evidence and signs the
bytes returned by atga_production.message(statement, role, reviewer_id)
using Ed25519 (not prehashed or arbitrary JSON). Signatures are encoded
as 128 lowercase hexadecimal characters in the signatures map keyed
by role. Signing occurs outside the verifier with separately held private
keys. Verification uses the fixed OpenSSL public-key operation without
shell invocation. Key custody, reviewer identity/independence, correctness
of evidence, clock integrity, fresh revocation distribution and trusted
verifier/runner provenance are external responsibilities. A signature
is not proof of the truth of the underlying claim.

A release assessment contains the embedded engineering audit, signed and
rejected requirements, topology-aware interface closures, and remaining
engineering, external and interface blockers. Only when all three sets
are empty is the status eligible-for-final-human-decision. Even then,
release_disposition is HOLD and execution, publication and deployment
authorization are all false. No automatic deployment, merge, signing,
branch protection modification or actual release action is implemented.
This is a point-in-time assessment and must be rerun before a decision.
No independent operational receipts or real keys are provisioned by CI.

Six regression tests use temporary synthetic Ed25519 keypairs and real
OpenSSL verification, testing role separation, signature tampering,
artifact changes, expiry, revocation, policy substitution, dependency
closure and unconditional HOLD. The aggregate benchmark now requires
77 tests across thirteen suites and 18 planning trials; the separate
browser job still requires seven scenarios and twelve timing observations.
The benchmark measures the deterministic candidate, not a deployed
interface. Actual interface functionality and release-specific evidence,
including a native benchmark of the implemented successor rather than
synthesis against the pre-feature baseline, remain necessary. All prior
independent security, privacy, accessibility, containment and provenance
requirements continue to apply.
