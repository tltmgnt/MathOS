# Security, privacy and provenance — R27

Status: scoped development threat model and release-review procedure.
Not an independent security audit, legal clearance or deployment approval.

## Assets and trust boundaries

Protect theorem recipes, proof packets, unpublished evaluation corpora,
worker credentials, local databases, user-supplied research inputs, audit
anchors and release artifacts. Trust only the selected reviewed source,
pinned checker environment, authenticated operator boundary and central
replay authority. Candidate workers and imported proof data are not proof
authorities. Domain verification and Lean kernel assurance are distinct.

| Threat | Existing or proposed controls | Residual risk / required action |
|---|---|---|
| Forged or replayed worker result | HMAC worker exchange, managed key generations/nonces, exact central replay | Provision distinct keys, rotate/revoke, authenticate encrypted transport; no public service asserted |
| Resource exhaustion or malicious input | Reviewed data-only recipes, renewable grants, local worker supervision | Full CPU/RAM/disk/network isolation, quotas and adversarial parser tests remain required |
| Unauthorized dispatch or disclosure | Opt-in approval gate, separate roles and anchored audit history | Trusted identity integration and mandatory enforcement are not yet established; direct SQLite/Python access bypasses local gate |
| Database tampering, rollback or quarantine loss | Record digests, fresh replay, audit anchors, managed key rotation procedures | Protect and test backups, preserve quarantine and nonce history externally; hashes alone do not prevent rollback |
| Corpus contamination or privacy leakage | Evaluator-owned salted commitments, challenge projection, explicit data classification | Keep private corpora, salts and keys off the public repository; no automatic secrecy guarantee |
| Supply-chain or license mismatch | Pinned Lean/Mathlib, source-bound selected-artifact report | Verify dependencies, actions, model/dataset licenses, attribution, actual release scope and known vulnerabilities |
| Unsupported scientific claim | Evidence contracts, independent validation requirements, negative-result reporting | Human review and external replication remain necessary |

Read the existing [managed worker procedure](MANAGED_WORKERS.md),
[worker supervision](WORKER_SUPERVISION.md), [approval gate](AGENT_APPROVAL.md)
and [independent evaluation handoff](INDEPENDENT_EVALUATION.md) before
operating the corresponding scoped interfaces. Their individual limitations
remain in force. The signed exchange authenticates a key holder, not a
person or mathematical truth.

## Privacy and retention policy (proposed operating requirements)

Use least privilege and dedicated scratch/central stores. Do not place
secrets, real participant identities, private evaluation keys, unredacted
logs or unpublished research inputs in public Git, CI artifacts or public
reports. Keep sensitive artifacts on access-controlled storage with an
operator-selected retention policy; encrypt backups and transport. Record
what is collected, why, retention period and authorized readers for each
actual deployment. Set deletion procedures for original data, derived
copies, backups and logs; this repository does not enforce retention or
guarantee erasure. A digest may correlate a private artifact and is not
an anonymization technique. Obtain appropriate permissions and consent
before including participant material.

## Scoped provenance inventory

The draft RELEASE_INVENTORY.v1.json names selected public artifacts and
records origin, kind, classification, license and redistribution status.
Unknown model revisions and redistribution rights remain explicit blockers.
The root LICENSE is Apache-2.0; this does not automatically clear third-party
models, data, dependencies, papers or generated artifacts. Record exact model
identifier/revision/license, source and dataset terms where known; do not
invent a model version or authorship. The initial inventory is illustrative,
not complete.

On a clean trusted checkout, write reports outside the checkout:

```sh
PYTHONDONTWRITEBYTECODE=1 python -m mathos.research.release_provenance \
  --inventory docs/portfolio/RELEASE_INVENTORY.v1.json \
  --source-sha "$(git rev-parse HEAD)" > /tmp/mathos-provenance.json
```

The auditor requires the selected commit to match HEAD, checks clean status,
and hashes only explicitly listed public regular Git blobs. It rejects
symlinks, out-of-tree paths and absent public files. Restricted/unknown
entries are withheld from the report except count and inventory commitment.
Keep the original inventory private if it contains sensitive metadata.
Public origins and paths are declared by the operator and can themselves
contain sensitive content; inspect them before disclosure. The audit is
not a content/secret scan, does not inspect all tracked files, and does
not verify submodule contents, installed dependencies or Git history.
Git commands must run in a trusted repository and environment.

## Human release review

A maintainer must choose the release scope and inspect the exact source,
complete artifact inventory, security/privacy controls, model/data provenance,
licenses and redistribution permissions, and actual verification reports.
A review decision uses version mathos-release-review/v1, report (the exact
report ID), reviewer, reference, and checks (booleans for security, privacy,
model_data_provenance, licensing, verification, release_scope). Supply
--review path/to/review.json to validate binding. Unresolved metadata or
unchecked fields prevent recorded checklist completion. Even a complete
checklist never grants release authorization or authenticates the reviewer.
See the [publication readiness checklist](../PUBLICATION_READINESS.md).
The actual decision and any publishing action require separate maintainer
authorization.

R27 remains partial: source and tests are present; actual clean release
review, secret scanning, dependency inventory, deployment controls,
security testing, privacy policy execution and human acceptance remain open.
