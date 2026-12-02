# Ω-105 — focused regression receipts and skip detection

Parent: PR #688, 57cf7c9d133713ac488385c99e2e9630802227e9.
All 13 observed parent workflow runs were queued at inspection.
Focused dynamics proof replay run 46722965092, job 142913089987,
was queued with no artifacts. No actual failed kernel test or
successful full-suite replay was available. Local GitHub checkout
still failed DNS resolution.

## Concrete verification gate improvement

The focused workflow previously accepted a successful unittest exit
and a nonzero test count, even when its required actual kernel tests
were skipped. The new standard-library receipt runner identifies the
13 required Lean/Mathlib test methods in the 11 focused suites by
their full unittest identities. Each must pass exactly once.
Zero tests, duplicate tests, skipped tests, expected failures,
unexpected successes, assertion failures, and errors block the gate.
The suite report records passed and missing required identities,
failure/error/skip categories and Python version. The workflow
retains JSON receipts and logs, source SHA and Mathlib SHA as
diagnostic artifacts, including on failure when upload is reached.
A receipt is a developer test result, not an authenticated kernel proof.

## Executed isolated controls

Python 3.13.5, isolated directory, no repository checkout.
Command: python -m unittest discover -s tests -p 'test_proof_regression_receipts.py' -v
Six tests passed, zero failures or skips.
Git blob hashes matched the locally executed files:
- mathos/research/proof_regression_receipts.py:
  3b2f73f4d6be3c3cff48351bdce39db25456d433
- tests/test_proof_regression_receipts.py:
  c7048cea7c4a734bd700befb837df3026b8b404d

Two separate synthetic CLI experiments also passed their assertions:
a skipped required method produced exit 1 and a missing-required
receipt; an explicitly passing synthetic method produced exit 0
and a passing receipt. These are synthetic control-flow tests, not
actual polynomial conservation or kernel executions.

No full-stack regression result, Lean proof, acceptance promotion,
or independent validation is claimed. Next: inspect actual focused
workflow outcomes, diagnose failed native tests and replay receipts.
