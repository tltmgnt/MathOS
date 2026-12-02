# Portable dynamics certificate reproduction (Ω-099)

The existing portable_theorems module transports theorem recipes.
This extension binds those recipes to a concrete typed dynamics job
and its mathematical certificate, not just a theorem goal.

## API

    from mathos.research.portable_dynamics import (
        export_packet, verify_packet, reproduce,
    )
    out = export_packet(memory, job, envelope, work_cap=100000)
    packet = out["packet"]
    exact = verify_packet(packet, work_cap=100000)
    result = reproduce(packet, work_cap=100000, check_cap=0)

Exact packets require no source theorem memory and contain the canonical
job, certificate envelope, null proof field, version and digest.
They can be serialized to JSON and verified without a discovery history.
The standalone check repeats the native typed verifier and its template
constraints. An exact packet is not a kernel proof.

For a kernel packet, use kernel=True, a configured source memory,
and positive work/check allowances. The source must freshly regenerate
its native proof, pass the dependency audit, and export its complete
dependency-first portable recipe closure. The packet binds the native
root and goal identities. Structural validation rejects inconsistent
record identities, wrong profile, missing/duplicate/out-of-order
dependencies, extraneous records, or a mismatching root goal.

    out = export_packet(memory, job, envelope, kernel=True,
                        work_cap=1000000, check_cap=100)
    result = reproduce(out["packet"], work_cap=1000000, check_cap=100,
                       mathlib_root="/path/to/pinned/mathlib")

Reproduction uses two new isolated in-memory theorem databases. First
regenerate the proof from the typed certificate and require the same
root and goal identities. Then import the portable recipe closure into
a second empty store via the existing importer, freshly replay it,
and audit its dependency graph. Neither database survives the call.
A well-formed but unrelated proof cannot satisfy native reproduction.

verify_packet checks an included proof closure structurally only; it
does not establish that the closure proves the certificate's native
goal. That stronger binding is checked by reproduce. Packet digests
are integrity checks, not signatures or proof authority. A source
quarantine prevents fresh export when the native replay fails; an
already exported offline packet cannot discover later source quarantine.

## Scope and regression controls

Exact dispatch supports the seven Ω-095 job kinds through native
verification. Kernel reproduction is conditional on each native route
being available and retaining its existing assurance scope. For
example, the Lyapunov route proves rational identities, not analytic
trajectory theorems or translator refinement. The same software and
pinned kernel are used in separate stores; this is developer
reproduction infrastructure, not independent third-party reproduction.

Regression controls cover JSON round trips for five native types,
rehashed semantic tampering, job-binding forgery, zero budgets,
missing checker, and conditional pinned Mathlib composed proof
reconstruction, reversed/incomplete proof closures and unrelated
valid proof substitution. A shared cooperative budget covers the
nested operations but does not bound all time, memory or bit sizes.

No successful external reproduction, runtime test result or
acceptance promotion is asserted. The preceding integrated and pinned
Mathlib workflows were queued at the initial Ω-099 inspection.
