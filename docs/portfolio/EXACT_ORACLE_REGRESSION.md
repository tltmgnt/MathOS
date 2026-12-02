# Ω-106 — standalone exact polynomial oracle regression

Parent PR #689, head 7a181d61bad70bb14b92da6b9b2e5b4ffe94b46e.
All 13 observed parent workflow runs were queued at inspection;
focused replay run 46723724785 had no artifacts. Local git ls-remote
failed DNS resolution. No native failure log or kernel result available.

The developer oracle previously used zip for polynomial products and
composition without checking monomial dimensions. Malformed inputs
could be truncated silently; native verification normally guards the
input, but the separate arithmetic checker should not rely on that
guard for these shape checks. Extracted the identity checker into a
standard-library-only module, adding canonical encoded coefficient and
dimension validation, bridge shape checks, closure bridge/basis
agreement, seed coordinate range checks and positive operator order.

Integrated audit reexports oracle, _poly and _need; downstream evaluation
and diagnosis continue to use the same entry point. The integrated CI
workflow additionally runs the standalone regression suite.

## Actual local results

Python 3.13.5, isolated directory, command:
    python -m unittest discover -s tests -v

Eight tests passed, zero failures or skips. Includes exact rational
multiplication, malformed dimensions and duplicate terms, discrete
and continuous invariants, a dimension-changing bridge, closure
coordinates, nonlinear energy/differential identities, cubic
dissipation and empty/constant operator rejection. All seven identity
kinds exercised using hand-built fixtures. Tested Git blobs match
committed files:
- mathos/research/dynamics_polynomial_oracle.py:
  29470afadef1b421962731f9d4980a97838d9ed0
- tests/test_dynamics_polynomial_oracle.py:
  bcadccac03f227e034f912ce67b682d04101b196

This is actual exact arithmetic verification of developer fixtures,
not discovery-engine execution, full integration, general native
certificate validity, Lean proof, or external validation. Oracle
assumes bounded fixtures and is not a resource-safe untrusted-input
service. Native verification remains responsible for provenance,
schemas, basis independence and search template checks. Integration
changes are unexecuted locally. No acceptance promotion or merge.
