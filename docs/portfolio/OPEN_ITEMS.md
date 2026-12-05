# MathOS — Open Items Register

Status as of 2026-11-28. Companion to [STATUS.json](STATUS.json) and
[OPEN_ITEMS.json](OPEN_ITEMS.json). Do not promote an open item to an achieved
claim in README, releases or marketing without linked acceptance evidence.

| Item | Status | Evidence |
|---|---|---|
| Persistent mathematical memory | Scoped prototype implemented | `remetheon/memory/store.py` |
| General autonomous theorem discovery | Partial, finite registered systems | `remetheonx/autonomy.py` |
| Independent scientific validation | Outstanding; internal reference checker exists | `remetheon/verify/rup.py` |
| P versus NP resolution | Unresolved; not claimed | This register |
| Production readiness | Not established | `tests/test_memory_verify.py` |

## 1. Persistent mathematical memory

Implemented: SQLite content-addressed statements, certificate replay, verified
provenance dependencies, portable export/import, hashes, checker-version tracking
and diagnostic audit. The existing guarded Hall witness memory and proof-template
library remain separate; do not replace their specialized admission checks.

The caller must supply a trusted checker binding the exact statement to its
certificate. Dependencies are provenance, not additional proof assumptions.
Verified rows are immutable through the API; a failed submission cannot downgrade
a prior verified row. `audit()` reports corrupt/failed records and dependents but
does not revoke or upgrade their stored status. Stale records require explicit
review or rebuilding into a fresh store with the current checker. Digests detect
corruption, not authenticate a producer; direct database writes are outside the
trust boundary.

Next: integrate existing templates using family-specific statement-bound replay;
add checker registry, version migration/revocation and Lean proof-term hashes.
Acceptance: rebuild from exported records in a fresh clone, clean audit, corrupted
row detected in CI, and demonstrated template reuse without bypassing admission.
Non-claim: persistent storage and replay are not general learning.

## 2. General autonomous theorem discovery

Existing bounded discovery and certification apply to registered finite families,
including the finite parity fragment in `remetheonx/autonomy.py`. Existing family-level
held-out tests do not establish generality.

Next: held-out families not used in development, logged propose/search/certify/store/reuse
loop, and discovery rates versus random or enumerative baselines with fixed seeds.
Acceptance: reproducible certification on genuinely held-out families with published
logs and baseline comparisons. General autonomous theorem discovery is not established.

## 3. Independent scientific validation

The new full-scan RUP/model checker is separate from solver state and indexing;
the repository already has an indexed RUP checker and internal cross-checks.
This is independent implementation, not external scientific replication. The
reference accepts a strict DIMACS subset, nonzero integer literals, non-tautological
RUP additions and a final empty clause; it is not a DRAT checker.

Next: pinned one-command reproduction package, external RUP/DRAT checker comparison,
precise claim preprint and expert review. Acceptance: an external party reproduces
the headline claims and provides a public, linkable report. CI passing alone does
not meet this criterion.

## 4. P versus NP

Unresolved. MathOS does not claim a resolution. Scoped proof-complexity results
(e.g. characteristic-dependent degree bounds in specified toroidal parity calculi)
are not universal lower bounds or a resolution of P versus NP. Continue scoped
research and Lean formalization, naming the exact proof system and assumptions.
Do not describe scoped results as solving P versus NP. A resolution claim requires
a complete proof, rigorous formal checking, an explanation of applicable known
barriers and independent expert acceptance. None is established here.

## 5. Production readiness

Research code only. The new tests exercise parsing, replay, tampering, dependency
integrity and deterministic step budgets; they are not a comprehensive security review.
Next: unified engine, versioned API, resource and timeout policies for all solvers,
security review, regression/fuzz CI, changelog and tagged release. The reference
checker uses a deterministic work budget, not a hard memory or wall-clock limit.
Acceptance: documented limits and a tagged release with verified regressions and
security review. Chronicle, Research and Scholar deployment is not established;
this change grants no deployment authorization and adds no scheduled triggers or
paid services.
