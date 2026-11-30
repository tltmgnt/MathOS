# Local REMETHEON evidence inspector

Run the existing faculty-review app from the repository root with an explicitly
selected research database:

```sh
python -m apps.tect_x_faculty_review.app serve --research-db /absolute/path/to/research.sqlite
```

Sign in as the existing administrator at http://127.0.0.1:8765, then navigate to
http://127.0.0.1:8765/research/evidence. No public exposure or proxy is authorized.
The standalone page is independent of the pending Research/Chronicle navigation
PR; it can be linked there after acceptance.

- `GET /api/research/v1/evidence?limit=25&after=RECORD_ID` lists stored metadata in
  ID order (not chronology), with a bounded page of at most 50.
- `GET /api/research/v1/evidence/{record_id}` checks the stored canonical body
  digest, projects original direct references and compares their indexed edges.
  It reports whether each direct reference exists and is directly quarantined.
  Records over 256 KiB or 100 direct edges are outside this UI's inspection budget.
  The underlying theorem engine is unchanged and has no new limits.
- Neither endpoint opens the writable theorem-memory constructor, runs Lean,
  checks recipe semantics, rederives goal IDs, checks transitive quarantine,
  or exposes proof recipes, claim graphs, or quarantine reasons.
- A matching digest is content consistency, not provenance attestation or
  mathematical correctness. A missing quarantine marker is not clearance.
  Replaying the exact theorem through the existing trusted backend remains
  necessary for any usable proof claim.

The UI renders stored fields as text and reports unavailable evidence rather
than fabricating results. Authentication and authorization are enforced by the
existing server-side session controls. No new external provider or deployment.
Independent browser, security, and release assurance are still required.
