# Commercial activation gates — operator runbook

All customer/payment evidence is private. The public repository contains only
synthetic fixtures and templates. Never store buyer data, API keys, invoices,
bank details or confidential code here.

| Gate | Required evidence | Status at publication |
|---|---|---|
| Synthetic demo | replay and negative-control CI pass at reviewed revision | pending CI |
| Offer | reviewed scope, actual capacity and terms | draft |
| Payment | verified merchant onboarding; test-mode transaction and refund procedure | unverified |
| Buyer | signed pilot scope and qualified customer | unverified |
| Delivery | scoped execution evidence and written acceptance | unverified |
| Economics | reconciled cash receipts, fees, refunds, labor, compute and overhead | unverified |

## Payment activation (manual, no account changes made)

1. Verify merchant eligibility, ownership, tax and service/refund obligations.
2. In Stripe test mode, configure a one-time USD 750 pilot price and test payment
   and refund flows. Do not collect live money at this stage.
3. Review the agreement, approved contact channel, fulfillment and refund policy.
4. Only after approval create a live invoice or payment link for an agreed pilot;
   confirm payment from the payment provider, not from a browser redirect.
5. Reconcile receipts, fees and refunds privately. Record only evidence references
   in a private copy of readiness input.

## Demo commands

    python -m unittest commercialization.test_readiness commercialization.test_demo -v
    python -m commercialization.demo > /tmp/remetheon-demo.json
    python -m commercialization.demo --replay /tmp/remetheon-demo.json

This is a demonstration of a finite check, not a customer deliverable or
external certification. The CI workflow runs only for relevant pull requests,
main pushes and manual dispatch. It is not a commercial compute service.
