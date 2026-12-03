# REMETHEON AI local workspace: independent acceptance checklist

Disposition: **HOLD**. This is a review protocol, not an acceptance receipt.

## Scope and trust boundaries

The reviewed subject is an exact clean Git commit and tree, run from a
trusted unprivileged local environment. The HTTP server is intentionally
limited to IPv4 loopback. It is not a multiuser service or authenticated
sandbox. Other processes running on the machine, browser extensions,
operating-system services, dependencies, and the user account remain
outside this isolation boundary. Do not expose it through a reverse proxy.

| Boundary | Implemented control | Remaining independent checks |
| --- | --- | --- |
| Local API | Exact Host and Origin, optional Fetch Metadata check, route allowlist, no CORS grants | Raw HTTP malformed requests, concurrent clients, slow connections, local-process abuse |
| Input | Bounded body size, strict JSON keys, finite numbers, depth and node limits, exact math parsers | Fuzz parsing, resource exhaustion, malformed Unicode, boundary arithmetic |
| Browser | CSP, no-store, frame denial, same-origin resource policy, text/MathML rendering | Browser CSP enforcement, injection and extension threat review |
| OCR | Bounded image dimensions, pixel-only PNG on stdin, temporary subprocess environment and timeout | Decoder CVEs, predecode resource exhaustion, actual subprocess isolation and dependency provenance |
| Speech | Explicit consent, stop/timeout, stale callback invalidation, local-labeled readback | Actual browser service destinations, retention, permissions, assistive technology |
| Session | Clear/reset and navigation cleanup, no app cookies or persistent learner profile | Browser restore/cache, OS memory/swap, extensions, concurrent sessions |
| Evidence | Canonical digest and current affine verifier replay | Independent checker and externally authenticated provenance |
| Accessibility | Named controls, skip link, section navigation, focus indicators, typed alternatives, reduced-motion CSS | Human keyboard and screen-reader testing, contrast and zoom audit, touch target and focus order review |

The OCR path no longer creates an explicit image file, but this does not
guarantee that libraries or the OS never retain bytes. Clearing data
cancels client requests and discards application-held state; it cannot
recall submitted processing, erase OS memory, or remove data from a
browser speech provider. Server socket timeouts are per blocking operation,
not a hard end-to-end denial-of-service bound.

## Independent review procedure

1. Retain the exact source commit/tree, dependency versions, runtime and
   review environment. Record fresh CI outcomes rather than required counts.
2. Run the complete native HTTP and browser tests, including malformed
   requests, metadata-free OCR input, all-panel reset, restored navigation
   and session isolation. Conduct independent security review of the
   source and optional native OCR dependencies.
3. Observe actual microphone consent and network behavior with the target
   browser and provider; verify local-only operation with speech off.
   Document provider limitations instead of assuming browser flags prove
   privacy.
4. Test keyboard-only navigation and all supported operations; use actual
   screen readers at representative mobile and desktop sizes, 200% zoom,
   high contrast, and reduced motion. Record inaccessible flows and
   remediation. Typed notation is an alternative to freehand drawing,
   not proof of equivalent full canvas access.
5. Replay retained research packets, including inconsistent and invalid
   evidence. An internally consistent packet can still contain an invalid
   proof. No access to the separate authenticated faculty research database
   is introduced by this workspace.
6. Have independent reviewers retain criterion-level artifacts and issue
   the appropriate signed statements through the separately reviewed
   assurance protocol (PR #700). Do not manufacture acceptance statements
   from fixture outcomes. Reconcile the two branches and rerun checks
   on the actual combined subject before acceptance.

Independent privacy, security, accessibility, native acceptance and
release decisions remain open. No WCAG conformance, penetration-test
certification, OS-level sandbox, provenance attestation or production
authorization is asserted.
