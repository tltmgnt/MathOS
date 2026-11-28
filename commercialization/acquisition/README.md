# Phase IV — acquisition and pilot intake

This folder is an undeployed, static customer-facing offer and offline
pipeline reporting tool. Open index.html locally in a browser. It has no
forms, trackers, backend, payment link, customer records or contact address.
Review the proposed offer and supply an approved business contact before
publishing it. No outreach or customer engagement has taken place.

Run from the repository root:

    python -m unittest commercialization.acquisition.test_pipeline -v
    python -m commercialization.acquisition.pipeline commercialization/acquisition/pipeline.synthetic.json

Use a private copy of the synthetic JSON for operator records. Never commit
actual prospects, contracts, evidence references or personal information.
The tool counts current stages, quoted amounts and follow-ups due as of the
selected date. It is not a CRM, transaction system, or conversion history.
Evidence references are operator supplied, not authenticated by the tool.

## Initial customer experiment (proposed)

Target software maintainers and academic or industrial research teams with a
specific computational reproducibility problem and a qualified buyer.
In the first two weeks, aim for 20 carefully selected organizations, 5
discovery conversations, 2 written scopes and 1 paid pilot. These are
experiment targets, not forecasts. Use relevant, permission-respecting
individual outreach; no scraping, automated bulk messages or fake case studies.

Suggested outreach copy, for review:
"Hello, I am developing REMETHEON, a scoped computational reproducibility
service built on MathOS. We replay one agreed finite computational result
and document outcomes, limitations and evidence. Would a short discussion
about a current reproducibility problem be useful? The proposed pilot is
USD 750, subject to agreed scope and feasibility."

Record responses and objections privately. Confirm fit before quoting; decline
work outside capacity, IP rights, privacy constraints or compute limits.
Measure actual conversions from dated stage history separately. Use the
commercialization revenue reconciliation procedure for actual cash, not
pipeline quotes. No live payment collection until the merchant and scope
gates in ACTIVATION.md are closed.
