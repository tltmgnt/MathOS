# Phase III — revenue operations (offline)

No Stripe account is connected to this implementation. No payment links,
merchant objects, live charges, refunds, or customer data are created.

## Local reconciliation

    python -m unittest commercialization.test_reconcile -v
    python -m commercialization.reconcile commercialization/ledger.synthetic.json

The fixture is four USD 750 simulated receipts. It is not sales evidence.
Copy the fixture outside this public repository for actual use. Enter only
USD integer cents, unique statement line IDs and private evidence references.
Use a separate ledger per month and mode. Enter processor opening and closing
balances and payouts from the same statement; enter bank-confirmed costs.
The supported simplified processor identity is opening + receipts - refunds
- fees - dispute debits + dispute credits - payouts = closing.
If the processor has reserves, adjustments, other currencies, or unsupported
movements, do not force a balance; reconcile them separately before use.
Payouts must also match bank deposits, accounting for transit timing.
Do not double-count payouts as revenue or mix test records with actual funds.
Tax reserves are a planning deduction, not an assessment of actual tax.
Do not commit real statements, customer IDs or evidence references.

## Payment activation gate (manual, blocked until authorized)

Follow ACTIVATION.md and the reviewed pilot scope. Use a separate Stripe
sandbox for a one-time USD 750 hosted payment link. Confirm test payment,
refund, signed webhook delivery and idempotent handling of checkout completion
and asynchronous payment success before any automated fulfillment.
Manual reconciliation here does not verify webhook signatures or payment status.
Confirm payment from provider records, not a success-page redirect.
Live collection requires merchant approval, reviewed terms, tax/refund policy,
customer consent and a signed scope; no automation enables live charging.
See https://docs.stripe.com/sandboxes and https://docs.stripe.com/payment-links.

## Sustainability gate

Track actual receipts, delivery acceptance, all costs and available bank cash
for three consecutive months. Obtain independent operator review and maintain a
cash reserve. A synthetic or balanced ledger alone does not establish revenue
or sustained self-funding.
