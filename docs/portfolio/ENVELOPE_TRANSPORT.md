# Private worker envelope transport — mTLS review candidate

This is a one-shot file transport for existing signed managed worker requests
and responses, not a remote worker service. It uses the Python/OpenSSL TLS
implementation, TLS 1.3 only, mutual certificate-chain verification against
an explicit CA bundle, sender hostname verification, and exact SHA-256
leaf-certificate pins at both peers. The receiver accepts one connection then
exits, including on failure. No remote shell, directory browsing, automatic
retry, provider calls, proof processing, or database access.

## Operator prerequisites

Use distinct trusted hosts and service identities on an isolated private
network or approved VPN. Only explicit loopback or RFC1918 IPv4 addresses
are accepted; no wildcard or public bind. Private addresses alone do not
establish isolation. Firewall the exact peer and port, verify network routes,
use encrypted private disks and private destination directories. The tool
does not provision hosts, network controls, a certificate authority, keys or
trust relationships. Obtain operator approval before listening or connecting.

Provision separate client/server certificates with appropriate TLS usages and
server SAN, private keys and CA via an approved PKI. Keep local key files
owner-only, non-symlink, single-link regular files. This version uses preloaded
unencrypted key files on protected storage, not an interactive passphrase or
hardware keystore. Exchange the exact leaf certificate SHA-256 fingerprints
and expected raw file digest via an authenticated independent channel.
Never trust an unverified certificate downloaded from the peer. Fingerprints
are not secrets but are security-critical; use reviewed rotation, replace
pins and revoke old credentials outside this tool. No CRL/OCSP service or
automatic certificate revocation; remove old pins and CA trust as applicable.
Keep the worker HMAC keys separate from transport TLS keys.

## One approved transfer

Use an existing signed managed-worker request, not a database, credential,
or arbitrary private document. The transport preserves exact bytes, including
JSON whitespace. Calculate the raw SHA-256 (e.g. sha256sum); certificate pins
are SHA-256 of DER leaf certificates (e.g. openssl x509 -in cert.pem -outform
DER piped to sha256sum). Substitute actual reviewed addresses, file names,
pins and digests; the uppercase examples are placeholders.

On the approved receiving host:

```sh
python -m mathos.research.envelope_transport receive \
  --address 10.0.0.12 --port 9443 --ca /private/ca.pem \
  --cert /private/receiver.pem --key /private/receiver.key \
  --peer-pin SENDER_CERT_SHA256 --expected-sha256 REQUEST_FILE_SHA256 \
  --file /private/incoming/request.json --approve-private-transfer
```

On the approved sending host, while the receiver is waiting:

```sh
python -m mathos.research.envelope_transport send \
  --address 10.0.0.12 --port 9443 --server-name worker-a.internal \
  --ca /private/ca.pem --cert /private/sender.pem --key /private/sender.key \
  --peer-pin RECEIVER_CERT_SHA256 --expected-sha256 REQUEST_FILE_SHA256 \
  --file /private/outgoing/request.json --approve-private-transfer
```

The expected digest is required on both ends. The receiver verifies the
declared length (1 byte through 1 MiB), exact digest and authenticated peer
before publishing the completed file via an exclusive hard link. Existing
destinations are never overwritten. The deadline is 30 seconds for the
socket exchange, including accept/connect, TLS handshake, frame and ack;
local filesystem and PKI operations are not globally deadline-bounded.
A failed or lost ack can occur after publication. Reconcile the destination
digest privately; do not retry blindly or delete an existing file.
A single bad connection can exhaust the receiver; no public listener or
DoS protection is claimed. The tool is not a sandbox and does not classify
the file as a valid signed envelope. The operator must supply only approved
envelopes. Successful transfer authenticates the pinned transport peer,
not the mathematical worker identity, task lease or proof.

Use existing managed_worker_cli / worker_supervisor on the worker with
explicit approval, signed request, local key and local DB. Transfer the
response back with separately reviewed receiver/sender certificate roles
and expected response hash. At the coordinator use existing managed accept,
which verifies worker identity, active key generation, nonce, expiry and
central exact kernel replay. Transport never calls acceptance. Restart/
rotation/recovery remains governed by the existing runbooks; reconcile
quarantine and revoke old worker keys after database rollback.

## Independent acceptance

The existing competitive CI adds real loopback mTLS tests using disposable
OpenSSL certificates: exact file bytes, private output, hostname and peer
pin failures, wrong client with same CA, missing client certificate, digest/
size tampering, no overwrite and explicit approval. Local TLS is not a
two-host deployment. Tab 2 should independently run the full signed task
round trip across two distinct operator-approved hosts, including host and
certificate identity, packet digest, worker restart, key rotation, expiry/
replay rejection, resource isolation and exact kernel replay. Record only
sanitized evidence and exact commit. No gate closure by this slice.

Production identity (OIDC/MFA), project-scoped ACLs, service accounts, quotas,
secret management, encrypted storage, monitoring and deployment security
remain separate outstanding work. No external costs authorized.
