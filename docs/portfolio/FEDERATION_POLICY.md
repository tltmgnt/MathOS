# Federated identity preparation — no external authentication enabled

The current local password/session system remains authoritative. This
candidate adds offline configuration validation and explicit issuer/subject
bindings to existing enabled reviewer/editor accounts. No browser
redirect, discovery, JWKS fetch, token validation, callback, SSO login,
MFA challenge, external service or session issuance is implemented. No
dependency, provider registration, credential creation or network call is
required. This is a preparation step, not working federation.

Copy federation.example.json into an owner-only private directory, set
mode 0600 and replace every placeholder using an approved identity provider
configuration. The issuer is exact HTTPS, client identifier explicit,
future redirect fixed to /auth/oidc/callback, generation fresh 32 lowercase
hex characters, accepted_acr a nonempty bounded list of provider-defined
assurance values, max_auth_age_seconds 60–900. A configured ACR string is
not evidence that MFA occurred: independently establish its semantics and
enforcement with the selected provider. No client secret goes in this file.
No discovery or DNS is performed by this tool. Invalid placeholders/values
must be replaced before real integration.

From repository root, after initializing/migrating the review DB:

    python -m apps.tect_x_faculty_review.federation_policy inspect --db /private/review.sqlite --policy /private/federation.json --approve-local-operation

Stop app and replay writers, back up the review DB and explicitly approve
all writes. The private subject manifest is a 0600 JSON object with exactly
one field, subject, containing the opaque exact provider subject obtained
through an independently verified administrative channel. No email-based
linking, self-registration or remote account linking. Example:

    python -m apps.tect_x_faculty_review.federation_policy bind --db /private/review.sqlite --policy /private/federation.json --user-id 42 --subject-manifest /private/subject.json --confirm-services-stopped --approve-local-operation

    python -m apps.tect_x_faculty_review.federation_policy revoke --db /private/review.sqlite --user-id 42 --confirm-services-stopped --approve-local-operation

One active prepared binding per non-admin account. A historical issuer/
subject identity cannot be reassigned to another local user, even after
revocation. Changing policy (including generation) makes active bindings
stale; revoke then explicitly rebind. Account disable/reset/reactivation
revokes bindings, not merely sessions. Session-only revocation retains
prepared bindings. Bind/revoke invalidate sessions when changed. Local
membership grants and historical reviews are not altered by preparation.
No external privilege claims affect local roles. Admin recovery remains
local. The identity digest is not a secret; predictable subjects may be
guessable. Keep the DB, manifests, policy, and reports private. Restore
requires reconciliation of retired identities and post-snapshot revocations.

## Future activation prerequisites

Select and review a maintained OIDC relying-party library and approved
provider; authorization code flow with PKCE S256, state and nonce bound to
a short-lived single-use login transaction; exact registered HTTPS redirect;
verified issuer, signature, audience/azp, expiry, nonce, auth_time and
provider-enforced MFA assurance; restricted algorithms and trusted JWKS
rotation; bounded network requests and no dynamic issuer from a request.
Map only a verified issuer/subject and current prepared binding to a live
local account. Recheck account state and membership, define secure cookie/
session lifetimes, logout and revocation, prevent password fallback for any
future federation-only account, and independently test mix-up, replay,
key rotation, MFA bypass, CSRF and account recovery. Do not trust reverse
proxy identity headers without a separate audited trust boundary. No custom
JWT parser or claims-as-authentication bridge is introduced here.
No public hosting, live provider enrollment or cost authorization.

The existing faculty CI tests actual local account/session behavior, private
configuration, identity non-reassignment, policy rotation, lifecycle revocation
and absent auth routes. No synthetic token is accepted as an authenticated
user. Independent provider integration and security acceptance remain open.


See the stacked [OIDC relying-party core](OIDC_CORE.md) candidate. The
application still has no external login route or federated session issuance.
