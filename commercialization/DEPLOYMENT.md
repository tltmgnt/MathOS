# Phase V — static release and operational launch gates

Status: local build only; no domain, hosting service, checkout or publication
has been configured. The preview is safe to inspect locally but is not a live
commercial offering. The optional inquiry-only build is gated on operator
review and remains nontransactional. Do not publish the preview as a live site.

## Build and inspect

From the repository root, using Python 3.11+:

    python -m unittest commercialization.test_release -v
    python -m commercialization.release commercialization/release.preview.json /tmp/remetheon-preview
    python -m http.server 8765 --bind 127.0.0.1 --directory /tmp/remetheon-preview

Open http://127.0.0.1:8765/ locally, inspect links and the synthetic report,
then stop the server. Choose a fresh output directory for each build.
The allowlist exports only the landing page, blank scope/brief, synthetic report
and manifest with SHA-256 digests. No ledgers, prospect data, settings, source
tree, customer records, secret keys or private evidence references are exported.

## Inquiry-only operational release

Keep a copy of release.preview.json outside the public repository. Obtain
review of the offer, business contact, privacy, terms, delivery capacity,
compute budget, hosting permission and rollback plan. Record private references
to the reviewed materials; select inquiry mode and an approved public business
email. Review the generated package before manually publishing to a host whose
terms allow commercial use, with HTTPS and a budget cap. Do not use free CI
runners for customer computations. The release tool does not verify the
authenticity or adequacy of the operator's review. It never deploys a site.

Before launch, confirm that all links work over HTTPS, no private material is
served, the operator can receive inquiries, the site accurately states
limitations, and rollback to the previous static release is tested. Store the
manifest and release revision privately. On an incident, unpublish the site
or restore the previous reviewed package and suspend customer intake.

## Paid service gate — separate and still open

The website has no checkout or payment integration, even in inquiry mode.
Stripe account authorization, test payment/refund, tax and service terms,
customer scope acceptance, verified payment and dedicated delivery infrastructure
are required before accepting money. Do not interpret a reviewed site or
synthetic evidence as an actual customer transaction or proof of self-funding.

Phase III and IV must be integrated before final operational review; this
branch is stacked on Phase IV. No new scheduled workflow or paid resource.
