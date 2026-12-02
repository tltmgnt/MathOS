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
python -m mathos.research.atga_release /path/to/clean-source --output /private/release-audit.json
```

For live observations, supply a JSON object with distinct numeric run IDs
for integration, execution and benchmark, and the independently reviewed
benchmark packet and digest:
```sh
python -m mathos.research.atga_release /path/to/clean-main --benchmark /private/atga-benchmark.json --expected-benchmark-sha256 REVIEWED_DIGEST --runs /private/run-ids.json --allow-live-public-ci --output /private/release-audit.json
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
