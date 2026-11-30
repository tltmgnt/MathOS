# Integrated Funding Operations Ω — release candidate

This release consolidates the sponsorship reconciliation, funding dashboard,
reserve-first optimization and expenditure governance modules into main for
review. The integrated rehearsal uses only the committed synthetic October
2026 inputs. It does not accept actual records or authorize any spending.

From the repository root:

    python -m unittest commercialization.test_reconcile commercialization.test_funding_release -v
    python -m commercialization.funding_release /tmp/funding-release-preview

Use a fresh output directory. Open index.html locally. The output contains
the dashboard, optimization proposal, incomplete review template, blocked
pending review, completed synthetic review and SHA-256 manifest. The digest
records byte integrity, not provenance or an authenticated approval.
The existing path-scoped commercialization workflow exercises this rehearsal
and retains only synthetic artifacts for seven days. No additional workflow
or schedule is introduced.

## Activation gates (operator checklist, not satisfied by CI)

1. Confirm the GitHub Sponsors profile is published, identity and payout
   onboarding are complete, and the intended recipient is correct. Check
   the MathOS Sponsor button before approving the other four rollout PRs.
2. Publish the approved tiers in GitHub Sponsors. Verify the public profile;
   do not create duplicate Stripe Connect accounts.
3. Separately complete the commercial Stripe sandbox, tax classification,
   California registration review, head-office configuration and checkout
   tests before any real pilot sales. Commercial billing and sponsorship
   settlements must remain separate.
4. For SLK, establish legal status or approved fiscal sponsorship, independent
   governance and separate accounts before any charitable solicitation.
5. Close a real reporting period privately. Match sponsorship records to
   processor balances, payouts and bank deposits. Record repository billing
   and cash paid once, with complete scope and actual cost attribution.
   Do not upload private records or actual reports to public GitHub.
6. Review current cash, reserves, obligations, restrictions, resource limits
   and technical milestones before any independent authorization. Closed
   historical data is not a prospective spending approval.
7. Compare actual matched workloads with required checks preserved. Report
   gross usage, billed cost, cash paid and runner minutes separately.
   Do not claim cash savings or self-funding from synthetic data.

## Evidence boundaries

Sponsorship receipts, commercial services and future charitable funds are
separate funding channels. The integrated preview reports no combined
surplus. Tests, fingerprints and balanced operator inputs do not establish
actual revenue, reviewer authority, nonprofit status, verified savings or
solvency. The software does not connect to financial providers, change
billing limits, launch payments, schedule tasks or perform transfers.
