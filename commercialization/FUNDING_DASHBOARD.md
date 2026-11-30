# Research Funding Intelligence Dashboard

Offline private-review dashboard with no external assets, network requests,
payment links or live API integration. It displays declared sponsorship scope,
four compute metrics and advisory limits, reconciliation blockers, commercial
ledger results, optional three-month commercial sustainability, and the
proposed charitable initiative. No combined surplus is computed.

From repository root:

    python -m unittest commercialization.test_reconcile -v
    python -m commercialization.funding_dashboard commercialization/sponsorship.synthetic.json commercialization/dashboard-commercial.synthetic.json /tmp/remetheon-funding-preview --sustainability commercialization/sustainability.synthetic.json

Use a fresh output directory whose parent exists; open index.html locally.
The adjacent report.json contains structured derived figures. Both are private
review outputs, not automatically publishable reports. Only synthetic fixtures
are committed. Actual records and outputs must remain outside the public repo.
The October example uses the existing October commercial sustainability ledger
without modifying the separate November fixture. Period and evidence modes must
match. The optional sustainability closing ledger must match the commercial
input exactly. A sponsorship recipient is not necessarily the commercial payee.

Gross metered compute, discounts, billed usage and paid amounts are distinct.
The commercial bank deposit field is unmeasured in this dashboard because the
monthly processor ledger alone cannot verify deposits. The chart/table is
declared scope, not a portfolio-wide budget or enforced billing cap. No
charitable revenue is implied, and no funds may be automatically allocated.
No new scheduled jobs or workflows are introduced; tests are part of the existing
reconciliation suite. Review all results before merging. 
