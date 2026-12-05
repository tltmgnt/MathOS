# Integrated dynamics evidence audit (Ω-097)

This cycle introduces a developer-run cross-engine regression harness for
the Ω-089–096 stack. It does not establish external reproduction,
formal implementation refinement or roadmap acceptance.

## Baseline CI inspection

At the initial inspection on 2026-12-01, each of PRs #673–679 had
one successful and ten queued pull-request workflow runs, and #680
had eleven queued. All 24 observed polynomial conservation,
pinned Mathlib and roadmap acceptance workflows were queued.
The query was scoped to the eight reported PR head commits and
the first page of their pull-request workflow runs. These counts
are a dated snapshot, not permanent results.

Latest stack baseline: #680, 8f12bf0a604af42a64dd56a51c9e021086045546.
Local repository retrieval was attempted but the runtime could not
resolve GitHub. No native regression or Lean execution is asserted.

## Developer experiment

Run from the repository root using Python 3.11:

    python -m unittest discover -s tests -p 'test_integrated_dynamics_audit.py' -v
    python -m mathos.research.integrated_dynamics_audit --output report.json

The fixed fixtures are a nonlinear energy-dissipation system
(100 dispatches) and a mixed discrete shear/linear bridge/oscillator
scenario (300 dispatches). Each is executed from an empty database
twice, once uninterrupted and once reopened at the midpoint:
800 planned outer dispatches, with a 100000 work-unit cap per
dispatch and zero checker allowance. Results, event counts,
charged work, job/certificate identities and dependency provenance
must agree exactly across the two executions.

The harness requires at least one checked certificate from every
one of the seven native engine kinds and at least one checked edge
from each of the five promotion rules. It specifically requires the
nonlinear energy chain to reach the differential operator D+2.

Every collected certificate is freshly verified by its native
engine and cross-checked by a separate developer-authored sparse
polynomial arithmetic implementation using exact rational coefficients.
For closure the oracle checks intertwining and seed reconstruction;
the native verifier separately checks independence. Every collected
edge is freshly replayed. Altered job bindings and forged rule names
must be rejected. Oracle-only negative controls exercise a false
invariant, incorrect dissipation and negative square weight.

The JSON packet contains fixture outputs, job and edge rosters,
certificate envelopes, event counts, resource accounting and a
SHA-256 digest of its deterministic payload. The exact-head CI job
adds source SHA and Python version and uploads the artifact only
after the tests and harness succeed.

## Assurance limits and next gates

No observed result is fabricated: the report is generated only by
successful execution, not committed as a predicted artifact.
The oracle shares fixture data and polynomial semantics with the
implementation, so this is a separate arithmetic path, not an
independent third-party audit. Fixed fixtures do not establish
general correctness or comparative efficiency. Midpoint restart is
not crash injection during SQLite transactions. Work accounting is
cooperative; the harness does not measure peak memory, wall-clock
performance or coefficient bit complexity. The integrated packet
uses exact symbolic assurance, not Lean proof replay. Existing pinned
Mathlib workflows remain a separate gate.

Before accepting R12/R25, inspect successful exact-head regression
and pinned Mathlib artifacts, investigate failures, replay provenance,
and obtain independent reproduction. No acceptance promotion,
merge, or main modification in this cycle.
