# Phase VI — self-funding evidence gate

This offline tool implements a proposed three-completed-month policy. The
default example is entirely synthetic. No actual receipts, reserves or
customer acceptance have been verified. It never authorizes distributions.

    python -m unittest commercialization.test_reconcile -v
    python -m commercialization.sustainability commercialization/sustainability.synthetic.json

Use private copies outside this public repository for actual ledgers. The
three most recent completed months must use USD, unique transaction IDs and
consistent mode. Reconcile processor opening/closing balances and payouts,
bank deposits, all costs, evidence of customer acceptance and independent
operator review. Document labor including owner work, compute, overhead,
other expenses, fees, refunds, disputes, tax reserves and unpaid obligations.

The available-cash bridge uses opening unrestricted cash plus verified payout
deposits less operating costs and amounts moved into tax reserve, plus
external funding less distributions. Enter available cash net of segregated
tax reserves. The simplified model requires deposits to match payouts within
each month and does not support transit differences, foreign currencies or
other transfers. If those occur, reconcile separately and do not force a pass.
No external funding, unfunded obligations, compute cap overruns, or negative
monthly operating/cash surplus may occur in the window. Opening/closing
balances must carry forward. Planned revenue and cost variances are reported
but not treated as actual receipts.

Default reserve policy: greater of USD 1,500 or two times the highest monthly
modeled cost (including fees, refunds, dispute debits and tax reserve) in the
window. These parameters are proposed and configurable. Review upcoming
obligations, seasonality, tax liabilities and cash needs before any allocation.
Cash above the reserve is not automatically distributable profit.

Synthetic example: USD 9,000 gross receipts, USD 3,785.40 three-month surplus,
USD 3,476.40 reserve target and USD 309 above reserve. It is not a forecast
or evidence of business activity. Actual data is operator-reported even if all
checks pass. Independent reconciliation and a signed review remain necessary.
