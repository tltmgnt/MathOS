# OIDC relying-party core — unwired candidate

Built on federation preparation #572; reconciled to main after its merge. The default application, local
password authentication and project authorization are unchanged. No OIDC
HTTP routes, browser cookie handling, session issuance or real provider
registration is introduced. This module is not a login service.

The library uses Authlib 1.9.10 for authorization URL creation, S256 PKCE
and authorization code exchange, and PyJWT 2.15.1 with cryptography for
RS256 verification. Separate optional requirements-oidc.txt is installed
by existing faculty CI for synthetic regression only. Direct libraries
are pinned; transitive packages are not yet hash-locked. Verify dependency
and license/security review before production. References:
https://docs.authlib.org/en/stable/oauth2/client/http/index.html
https://pyjwt.readthedocs.io/en/stable/api.html

The trusted caller supplies an explicit private provider manifest with
exact fields version (remetheon-oidc-core/v1), policy_digest, authorization_endpoint,
token_endpoint, kid and public_key_pem (one RSA public key, 2048–4096 bits).
The issuer and both endpoints must use HTTPS and the same origin; pinned
public key and kid must be provisioned by a separately verified administrative
channel. No discovery, dynamic JWKS or URL from token headers. The selected
narrow profile requires a single string audience and RFC 9207 response issuer.
No algorithm negotiation. A trusted caller supplies a client secret and
transport factory explicitly; there is no default exchange transport, and
the authorization-URL-only path mounts denial adapters. The code uses the
library's client_secret_basic and PKCE code exchange with a five-second
request timeout, no redirects and environment proxies disabled. The provided
adapter must enforce response-size limits and trustworthy HTTPS itself;
the core bounds JSON response and ID/access token fields only after the
transport has returned; rejects non-200 and non-JSON responses. It is not
a production HTTP transport.

One process holds at most 32 login transactions for 180 seconds; one
outstanding per browser correlation value, consumed before exchange.
A future HTTP integration must generate a fresh unpredictable browser
binding in a secure HttpOnly cookie, not accept an arbitrary query value.
No shared state or multi-process use; restart invalidates all transactions.
The core verifies signature, fixed issuer/audience, token header/kid,
nonce, expiry, issue time, auth_time, configured ACR, optional azp and
at_hash/c_hash, with no clock leeway and a 600s ID-token lifetime ceiling.
It rechecks the private trust configuration and current enabled local
non-admin binding, returning an account-match observation only. It does
not trust email/roles from claims. Matching ACR is not independent evidence
that the provider actually enforced MFA. No tokens or secrets in output;
errors collapse to a generic rejection. No sessions are created.

Tests use real generated RSA keys, actual Authlib form encoding/exchange
over a synthetic requests BaseAdapter, real PyJWT validation, actual
local binding store, and negative tests for nonce/audience/issuer/key,
mix-up, age, assurance, hash, replay, expiry, revocation, policy changes
and absent login routes. No external service or network calls in tests.
Run from apps/tect_x_faculty_review after installing normal requirements,
pytest/httpx and requirements-oidc.txt:

    python -m pytest -q tests/test_oidc_core.py

Before any live integration: approve provider and budget, pin vetted
metadata and keys, independently verify ACR semantics, implement bounded
HTTPS transport and rotation, secure cookie/state callback and single-use
session issuance with transactional binding/account recheck, federation-only
password fallback rules, logout/revocation, rate limiting, audit, independent
adversarial testing and recovery. Re-evaluate deployment architecture and
do not expose the current local staging application externally. No gate
closure, provisioning, credential activation or provider expenditure.
