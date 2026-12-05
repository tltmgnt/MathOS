# Sponsorship operations and transparency

This runbook is a proposed manual process; no new workflow, scheduled job,
payment integration, bank action or distribution authorization is added.

## Activation

1. Complete GitHub two-factor authentication, identity, tax and payout
   onboarding in GitHub Sponsors. Do not open a duplicate Stripe Connect
   account simply because synchronization is pending.
2. Confirm the actual legal recipient and reporting obligations, including
   whether sponsorships are personal or business income. The GitHub owner
   and Precision Loop DBA are not automatically the same payee.
3. Review and publish the sponsor profile and selected tiers in GitHub.
4. Confirm the live profile, then merge the reviewed FUNDING.yml.
5. Verify the repository sponsor button and linked profile. Keep the
   commercial and charitable channels separate.

## Monthly close

Use a private ledger and reconcile GitHub Sponsors exports against processor
payout records and bank deposits. Capture gross sponsorship receipts, refunds,
fees, net processor amounts, payout timing, opening and closing balances,
and eligible research expenditure. A payout is a transfer, not new revenue.
Distinguish earned revenue from cash receipts and avoid double-counting.
Do not infer zero actuals from missing records. Tax treatment requires review.

The aggregate public report template is intentionally blank: null means
unmeasured, not zero. Replace values only after reconciliation, owner review
and privacy screening. Publish aggregate totals only; never commit bank
statements, donor/sponsor identities, tax IDs, tokens, raw exports, or
private evidence references. A report can state the reconciliation method
and aggregate status without exposing private data.

## Compute controls

Budget actual commercial compute separately; never use free CI as a paid
customer compute service. Use bounded resource budgets, cancel redundant
workflows where appropriate, and review usage before increasing spend.
Record discounted or included usage separately from actual cash expense.

Sponsorships are not customer pilot receipts for the existing commercial
self-funding gate. The proposed allocation percentages in the commercial
allocation model do not automatically apply to sponsorships or charitable
funds. No transfers or owner distributions are authorized by this runbook.

## Publication and rollout

Start with MathOS, confirm the published profile and approved beneficiary,
then review the other repositories individually. Preserve any existing
funding files; only add an account-wide default funding file if its scope
and recipient have been explicitly approved.
