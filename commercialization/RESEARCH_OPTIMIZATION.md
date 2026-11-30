# Financial Optimization Ω

An offline exact finite-subset optimizer for a reviewed GitHub sponsorship
research budget. It does not allocate commercial revenue or charitable funds,
change GitHub quotas, cancel workflows, spend money or schedule research jobs.

    python -m unittest commercialization.test_reconcile -v
    python -m commercialization.research_optimization commercialization/sponsorship.synthetic.json commercialization/research-optimization.synthetic.json

## Constraints

Use a private reviewed sponsorship record with complete declared scope,
reconciled processor and payout balances, and no repository budget overruns.
The proposed cash envelope is the lesser of current unrestricted cash and
the reported cash remainder, less protected reserves and additional unpaid
commitments, floored at zero and capped by the operator. Include tax liabilities,
restricted funds and commitments in the review, avoiding double counting.
No assumptions are made about future donations, customer revenue or compute
discounts. The candidate cost must budget the full estimated gross amount
as billed and at least that amount in cash. All four resource metrics must
fit the remaining same-period repository limits; a separate portfolio cash
and runner-minute cap also applies. Do not treat this same-period historical
fixture as authorization to run jobs in a closed period. Refresh actual cash
and current-period usage for any prospective decision.

Each task has reviewed integer value points (1–100), a repository, cost
vector, prerequisites and an optional exclusive group for alternative ways
to accomplish the same objective. Unreviewed candidates are excluded.
Cyclic or unknown prerequisites fail closed. At most 16 candidates are
accepted; all subsets are considered, subject to the constraints. Maximize
reviewed points; ties minimize proposed cash, then minutes, then sorted IDs.
This is exact only for the finite declared model, not real-world merit,
scientific discovery, a financial return or proof of optimal research.

## Synthetic example

Six candidates; five repository budget envelopes. Existing simulated cash
remainder USD 620, reserve USD 500, commitments USD 100, incremental cap USD
10, runner cap 2,500 minutes. Exact selection: math-replay, quantum-check,
research-lineage; 24 points, USD 9.50 planned cash, 2,200 runner minutes.
USD 0.50 of the discretionary envelope remains. The alternate math replay
is excluded by the exclusive-group constraint. Deferred work is not
equivalent to actual savings; validate necessity, estimates and required
checks before modifying CI. The synthetic fixture does not represent an
actual bank balance, approved reserve, income or spending authorization.

## Operational review

Review broad CI triggers, overlapping tests and path filters with maintainers;
retain mandatory verification and branch protections. Propose alternatives
rather than cancelling or skipping checks automatically. Record actual
usage and cost before and after any approved change; do not claim savings
from the optimization score. Never use free CI as a commercial compute
service. Keep private inputs and outputs outside the public repository.
No new workflows or scheduled jobs; the existing reconciliation CI runs the
new regression tests.
