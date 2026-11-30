# GitHub Monetization Ω — Phase III

Offline, dependency-free sponsorship reconciliation and resource-budget assessment.
This is a separate sponsorship ledger, not the commercial customer ledger or
a charitable accounting system. The five-repository fixture is synthetic and
its limits are proposed examples, not current usage, forecasts or enforced budgets.

Run from the repository root:

    python -m unittest commercialization.test_reconcile -v
    python -m commercialization.sponsorship commercialization/sponsorship.synthetic.json

## Monthly close

Use private records outside this repository. Reconcile GitHub Sponsors receipts,
refunds, fees and dispute adjustments to the payment processor opening and closing
balances. Reconcile payout transfers separately to bank deposits using opening and
closing in-transit balances. Enter all amounts as integer USD cents; never combine
commercial sales, charitable gifts, or different currencies. A payout is not revenue.

Provide complete reviewed evidence for the declared repository scope. Missing usage,
unbudgeted repositories, unreconciled balances and budget overruns are blockers.
Unknown usage or expenses are not zero. Record shared or unallocated costs explicitly
using a separately budgeted scope entry where appropriate. Do not claim complete
portfolio coverage from this five-repository example. For portfolio-wide analysis,
include all relevant repositories and shared charges and review coverage.

For each repository record gross metered usage, included credits/discounts, net billed
usage, cash actually paid during the reporting month (which may settle earlier invoices),
and runner minutes. Gross less discounts must equal billed usage; other invoice
adjustments require separate reconciliation before using this simplified model.
Attribute payments once only. If timing or allocation cannot be established, do not
claim complete coverage. Other research cash expenses exclude compute payments already
counted. Reconcile actual labor, invoices, reserves and obligations separately.
The cash remainder is not profit or distributable surplus.

Each repository has four independently reviewed limits: gross usage, net billed
usage, cash paid and runner minutes. At 80% of a positive limit, a warning is returned;
above the limit, the policy fails. Zero caps permit zero usage only. These are advisory
checks, not GitHub spending limits, and no API writes or schedules are added.
Review broad workflow triggers, path filters, concurrency and duplicate work before
authorizing more compute. Never use free CI for commercial customer workloads.

## Synthetic scenario

| Metric | USD |
|---|---:|
| Gross sponsorship receipts | 1,000 |
| Refunds and fees | 50 |
| Net processor receipts | 950 |
| Payout transfers | 900 |
| Bank deposits | 880 |
| Gross metered compute | 180 |
| Included credits/discounts | 170 |
| Net billed compute | 10 |
| Compute cash paid | 10 |
| Other research cash expenses | 250 |
| Cash after reported research expenses | 620 |

Processor closing balance USD 50; payout in transit USD 20. None of this is actual
income or expense. Positive cash movement is not proof of self-funding.

## Review and publication

Do not upload actual ledgers, account references, personal sponsor details or raw
billing records to the public repository. The evaluator always returns publication
and distribution authorization false, including for operator-reported actual data.
Review private records and use the existing aggregate sponsorship-report template
only after appropriate reconciliation and privacy review. Sponsor profile and payout
eligibility still require confirmation; SLK is a proposed initiative, not a verified
charity. No actual funds, payments or financial accounts are modified.
