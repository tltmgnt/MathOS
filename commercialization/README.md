# REMETHEON commercial readiness — phase I

Status: proposed pilot preparation, not a launched service or validated revenue.
This is a local planning tool inspired by TGA Ω finite AND/OR dependency
semantics; its authored business routes are not independently validated.
No customer records, payment credentials or production compute are included.

## Run locally

From the repository root with Python 3.11+ (standard library only):

    python -m commercialization.readiness commercialization/example.json
    python -m unittest commercialization.test_readiness -v

Keep actual evidence and customer records outside this public repository.
The example is synthetic. Copy it to a private location for operator use.
A documented gate requires a nonempty evidence reference, but the tool does
not authenticate that evidence. It reports inclusion-minimal completion sets
and hitting-set blockers for the three modeled routes. The financial model
uses integer cents; actual records must be independently reconciled.
The result never asserts self-funding merely from a scenario.

## First offer: scoped reproducibility review

Proposed price: USD 750, subject to a signed scope and acceptance criteria.
Target: software teams and researchers with a finite, replayable computation.
Deliverables: input inventory, versioned execution environment, replay log,
test outcome, discrepancy register, limitations and a short evidence report.
No promise of a new theorem, independent certification, investment advice,
accreditation or successful proof. Do not accept arbitrary executable code
without isolation or confidential materials without suitable arrangements.
Agree on scope, delivery timing, payment and refunds before accepting work.
See PILOT_TEMPLATE.md.

## Closure sequence

1. Establish a verified public synthetic sample and scope.
2. Obtain qualified customer interest and signed pilot scope.
3. Set up an approved invoice or payment link in the operator's payment account.
4. Deliver on dedicated, budget-limited compute; use GitHub Actions for CI only.
5. Obtain written customer acceptance; reconcile collections, refunds, fees,
   labor, compute, overhead and taxes.
6. Require at least three consecutive reconciled profitable months and a
   reserve before claiming sustained self-funding (proposed policy).
7. Validate repeat demand, secure hosted compute and privacy controls before
   selling subscriptions. No automatic charges or account changes are made.

The November 2026 billing screenshots showed USD 523.42 gross metered usage,
USD 0 billed, and USD 408.71 gross MathOS usage; these are historical context,
not a recurring cash expense. The USD 750 fixed monthly scenario is a planning
allowance, not a verified cost. Payment fees and labor are estimates.

## CI controls

The accompanying proposed concurrency change preserves existing test steps and
triggers. It cancels superseded non-main automatic runs within the same
workflow/ref, while retaining independent main and manual runs.
It does not solve all push/PR duplication. Review required check behavior,
artifact retention and proof provenance before merging. Path filtering and
test consolidation require a separate dependency audit.
