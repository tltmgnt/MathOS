# Ω-104 — focused proof-replay compatibility and execution evidence

Parent: PR #687, 4a4895a40259e2fab0d4e4323d40c444248a2e9a.
All 13 observed parent workflow runs were queued, including polynomial
regression 46722046530, integrated audit 46722046153, bounded evaluation
46722046215, and pinned Mathlib 46722046131. No completed parent
regression was observed. Local git ls-remote failed to resolve github.com.

## Concrete source-inspection fix

Portable proof export previously mapped an exhausted structural-audit
budget to rejection. Receiving proof reproduction mapped an exhausted
final audit budget to unconfirmed replay. Both now share a fail-closed
status gate that preserves resource deferral, rejects structural/index/
quarantine faults, and leaves unexpected or checker-failure outcomes
unconfirmed. Only the expected stage-specific success is accepted.
No packet or reproduced proof is returned for a deferred audit.

## Executed local evidence

The standalone new module and its test file were created in an isolated
directory, executed with Python 3.13.5, and then committed with matching
Git blob identities verified through the repository connector.

- mathos/research/replay_audit_status.py:
  e940d5097ffc7dda970a9500322fc13f3a80a979
- tests/test_replay_audit_status.py:
  13c1f1ebe51ded2b10a7a0970053acfd1c1a3f85

Command: python -m unittest discover -s tests -p 'test_replay_audit_status.py' -v
Result: four tests run, four passed, zero failures or skips. These
exercise the pure status gate only, not a repository checkout, SQLite
reconstruction, Lean, or Mathlib. Two additional simulated control-flow
tests in the portable dynamics suite are registered but not run locally.

## Focused exact-head CI

The new focused dynamics proof replay workflow uses the existing
Lean 4.14.0 and exact Mathlib 4bbdccd9c5f862bf90ff12f0a9e2c8be032b9a84
setup. It isolates eleven dynamics/dependency suites from unrelated
earlier failures in the large Mathlib job, checks for nonempty test
discovery, preserves individual logs even on test failure, and captures
the source and Mathlib SHA. It is a developer regression workflow;
no test execution or kernel success is asserted until CI completes.

No new roadmap acceptance, independent evaluation, merge or main change.
