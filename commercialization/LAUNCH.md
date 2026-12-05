# REMETHEON integrated commercial launch candidate

Status: pre-commercial, not a live service. This integration completes the
remaining phase V and VII code deltas on main, following the phase VI merge.
The shared commercialization CI preserves readiness, demo, reconciliation
and acquisition checks, adds release and financial policy checks, and retains
a synthetic static preview for operator review. No automatic deployment,
hosting purchase, payment, outreach or money transfer is configured.

## Review the candidate

Review all required repository checks. Download the commercialization workflow
artifact named remetheon-commercial-preview, extract it and open index.html
locally. It contains public templates, synthetic evidence and a content-hash
manifest, not a live website or external customer evidence.

Alternatively, from the repository root:

    python -m unittest commercialization.test_readiness commercialization.test_demo commercialization.test_reconcile commercialization.acquisition.test_pipeline commercialization.test_release -v
    python -m commercialization.release commercialization/release.preview.json /tmp/remetheon-preview
    python -m commercialization.sustainability commercialization/sustainability.synthetic.json
    python -m commercialization.allocation commercialization/sustainability.synthetic.json commercialization/allocation.synthetic.json

Use a fresh preview directory. Merge only after required checks and review.
Verify the integrated changes before closing superseded PRs #382 and #384.

## Operator decisions and evidence

| Obligation | Acceptance evidence |
|---|---|
| Commercial offer | Approved scope, price, capacity, terms and refund policy |
| Business contact | Approved public business email and tested private inquiry handling |
| Hosting | Approved host allowing commercial use, HTTPS, budget, rollback |
| Payment | Authorized merchant account, sandbox payment and refund, verified provider records, reviewed webhook and fulfillment controls where applicable |
| Delivery | Dedicated isolated budget-limited compute and signed scope |
| Demand | First real paying customer and documented acceptance |
| Self-funding | Three consecutive completed months of reconciled actual cash, cost and reserve evidence |
| Allocation | Independent review of cash, commitments, taxes and approved allocation |

Keep all actual customer and financial records, contracts, evidence references
and secrets outside this public repository. Never use free CI as a commercial
compute service. Synthetic fixtures do not justify charges or distributions.

## First customer experiment

Review the proposed USD 750 pilot before relevant individual outreach.
Initial targets: 20 suitable organizations, five discovery conversations,
two written scopes and one accepted paid pilot. Targets are not actual
prospects or sales. No automation sends messages.

After a buyer agrees, verify the merchant and service terms before requesting
payment. Confirm provider-side payment, deliver the scoped report, and
reconcile actual cash and costs privately. Use the sustainability gate after
the required history exists. Allocate nothing automatically.

The next business milestone is the first accepted paid pilot, not additional
synthetic revenue modeling.
