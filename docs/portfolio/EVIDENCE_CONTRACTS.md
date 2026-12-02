# Claim, evidence and result contracts — v1

Scope: exact theorem-memory and existing domain-router claims only. The
contracts wrap the legacy APIs without changing their stored graph IDs,
proof recipes or domain certificate format.

| Envelope | Identity binds | Meaning |
|---|---|---|
| mathos-claim/v1 | kind, exact target, native target ID, declared source SHA | requested theorem or domain observation |
| mathos-evidence/v1 | claim ID, kind, candidate | untrusted theorem record ID or domain certificate |
| mathos-result/v1 | claim ID, evidence ID, status, assurance, observation | recorded replay outcome |

Each identity is SHA-256 over the canonical UTF-8 JSON body with sorted
keys and no NaN. Unknown versions, extra fields, wrong bindings and
incompatible assurance/status combinations fail validation. There is
no implicit version migration. The existing APIs remain compatible;
future schemas must have explicit migration and validation rules.

Example:

```python
from mathos.research import domain_router
from mathos.research.evidence_contracts import claim, evidence, replay, recheck_result

body = domain_router.request("prime.count", {"n": 10})
# Supply the actual selected source commit when recording a real run.
c = claim("domain", body, source_sha="a" * 40)  # illustrative fixture
e = evidence(c, domain_router.compute(body))
r = replay(c, e, work_cap=1000, check_cap=1)["result"]
assert r["observation"] == 4
assert r["assurance"] == "domain_replayed_not_kernel"
assert recheck_result(c, e, r, work_cap=1000, check_cap=1)["matches_previous"]
```

For a theorem claim pass a target dictionary containing profile and graph,
and use the theorem-memory record ID as candidate. Supply the trusted
TheoremMemory instance to replay. The whole dependency closure is checked
by its existing backend; wrong graphs and quarantined records do not
yield fresh positive evidence. Insufficient allowances return deferred.
Domain observations can be resolved or inconclusive; neither is a Lean
proof. Rejected, unavailable and deferred outcomes carry no assurance.

A JSON result, including a correctly recomputed digest, is not an
authenticated proof. Call recheck_result before using historical evidence.
It reports whether a fresh replay matches the historical record and
whether the fresh result is positive. Neither an asserted source SHA nor
a result hash authenticates the origin, environment or independence of a
reviewer. This API does not authorize deployment or publication.

The work allowance is not a wall-time, allocation or total arithmetic
bound. Domain computations retain their existing accounting limitations.
A single proof dependency replay can need a larger checker allowance.

R19 remains partial until the new regression workflow passes and the
acceptance review is recorded. No external evaluation or full-system
migration is claimed.
