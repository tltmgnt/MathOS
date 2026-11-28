# Phase VII — reserve-first surplus allocation

This is a proposed offline policy, not a payment, investment or distribution
system. It makes no transfers and never authorizes owner distributions.
Use only private operator-reviewed actual records outside this repository.

    python -m unittest commercialization.test_reconcile -v
    python -m commercialization.allocation commercialization/sustainability.synthetic.json commercialization/allocation.synthetic.json

The three-month sustainability assessment is recomputed. Failed criteria
produce zero discretionary envelope. The envelope is capped by the lesser
of uncommitted cash above reserve, retained earned surplus in the assessed
window, and the operator's allocation cap. The cash check uses the lesser
of last reconciled and current available cash. Deduct upcoming commitments
not already covered by the protected reserve, and prior reserved allocations
not already spent or counted in distributions. Do not double-count them.
Review upcoming taxes, liabilities, disputes, contract commitments and
current bank balances before considering a proposal. The simplified model
cannot authenticate records or prevent reuse of stale inputs; maintain a
private commitment ledger and refresh after every approval or expenditure.

Proposed weights, configurable with a minimum 25% retained buffer:

| Category | Weight |
|---|---:|
| Additional retained buffer | 30% |
| Research and validation | 25% |
| Infrastructure | 20% |
| Customer acquisition | 15% |
| Owner compensation | 10% |

Allocation uses integer cents and sends rounding residue to the retained
buffer. Owner compensation here is a proposed discretionary bucket, separate
from already recognized labor costs; review tax and legal treatment before
any payment. Research and infrastructure budgets require measured value,
resource caps, and no use of free CI runners for commercial workloads.

Synthetic example: reserve USD 3,476.40, uncommitted envelope USD 309.00,
additional retention USD 92.70, research USD 77.25, infrastructure USD 61.80,
customer acquisition USD 46.35 and owner compensation USD 30.90. No real
funds are represented. No allocation is executed.

## Operational handoff

Merge reviewed phases, verify combined CI, approve contact and commercial
hosting, validate merchant sandbox and fulfillment, acquire a real customer,
deliver and reconcile the first project. Only after three completed months
with documented evidence and independent review should the operator consider
a surplus proposal. Further development is not a substitute for customer
validation. Keep real financial and prospect records private.
