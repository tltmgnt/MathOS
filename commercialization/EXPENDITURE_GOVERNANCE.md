# Research Expenditure Governance Ω

Offline advisory review of a finite optimization proposal. This is not
authorization to spend money, execute research or modify verification workflows.

    python -m unittest commercialization.test_reconcile -v
    python -m commercialization.expenditure_governance commercialization/sponsorship.synthetic.json commercialization/research-optimization.synthetic.json > /tmp/research-review.json

The generated review is intentionally incomplete. Fill it with reviewed
milestone objectives, acceptance criteria, retained mandatory check names,
alternative review records, and distinct finance and technical reviewer
identifiers. For synthetic rehearsal use synthetic labels only. Then run:

    python -m commercialization.expenditure_governance commercialization/sponsorship.synthetic.json commercialization/research-optimization.synthetic.json --review /tmp/research-review.json

Keep actual reviews and output outside this public repository. The SHA-256
digest binds the exact sponsorship and optimizer input content. It does
not authenticate a reviewer or evidence, prevent replay, or prove approval.
Any change to the inputs requires a fresh review; independently confirm
current period, cash, obligations and authorization before any execution.
The existing optimization fixture is a closed historical synthetic period.

## Expenditure gates

- Recompute and pass the sponsorship baseline and constrained optimization.
- Review available unrestricted cash, reserves, and outstanding commitments.
- Record each selected milestone and its acceptance criteria.
- Require different finance and technical reviewer identifiers; verify actual
  independence and authority outside this tool.
- Review alternatives and preserve all mandatory checks and branch protections.
- No selected task may be missing a review, and pending/rejected reviews block.

Do not remove tests based on overlap alone. Review workflow triggers, concurrency,
path filtering, required checks, and repeated evidence replay with maintainers.
For any approved change, record baseline and candidate workload/environment
fingerprints, required and passed checks, evidence references, gross metered
usage, billed usage, cash payments, and runner minutes in a comparison record.
Both measurements must refer to comparable workload and environment, retain the
same required checks, pass them, and have reviewed cash attribution. Otherwise
differences are withheld. Cash paid can differ from billed usage due to timing.
Compare like-for-like billing allocations and document timing separately.

Positive before-minus-after differences are descriptive, not proven causal
savings. Do not add comparisons across overlapping workloads. No reduction in
gross consumption automatically implies cash savings. No value-point score
proves scientific merit or financial return. Comparisons are a separate
retrospective report; their absence does not constitute an execution approval.
No actual workflow audit or provider mutation is performed by this module.

All output states leave spending, workflow changes, scheduling and transfers
unauthorized. No new CI workflows or schedules are introduced. The existing
reconciliation suite covers the new regression tests.
