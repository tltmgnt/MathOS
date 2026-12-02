# Failure-directed dynamics research (Ω-101)

This layer consumes the frozen Ω-100 evaluation JSON and does not
assume that a missing certificate refutes a mathematical claim.

## Usage

    python -m mathos.research.failure_directed_dynamics --evaluation report.json --output diagnosis.json
    python -m mathos.research.failure_directed_dynamics --evaluation report.json --output adaptation.json --retry

The input must match the public protocol digest, all fifteen case/arm
rows, dispatch and work contracts, and the aggregate summary.
Each positive candidate is independently rechecked through portable
exact reproduction and the developer arithmetic oracle. Derived jobs
must have a reachable, freshly checked, typed origin from the root
roster. Incorrect reported hits, rejected candidate rechecks,
unconfirmed dependencies and unexpected negative-control hits require
integrity review. Report digests are not authentication. Completeness
of the source run, omitted discoveries, event counters and work
measurements cannot be independently established by these checks.

## Fixed adaptation policy

Only autonomous arms with unresolved declared targets and no integrity
or operational error are eligible. The policy selects at most one
retry per case, in the following priority order:

1. Reported work denial: double the per-dispatch cooperative work cap.
2. Reported capacity event: double the maximum roster size.
3. Otherwise: double the dispatch budget.

All other protocol values, mathematical fields, observables, rates,
powers and target definitions remain fixed. Static reference arms
are not adapted. A case with no positive target does not trigger
a retry merely because a designed negative control remains unresolved.
Reported native rejection or dependency blocking requires review even
when there is no positive target.

The retry starts from an empty theorem-memory database. Its positive
claims are rechecked using the same rules as the original evaluation.
Gains, losses, integrity issues, unchanged outcomes and original/retry
search charges are recorded separately. A gain is not a causal
superiority claim: the budget changed, and there is no matched
increased-budget control. Event categories are diagnostic clues,
not target-specific causal explanations. There is no unbounded
self-modification, new mathematical rule invention, or automatic
promotion of acceptance.

## Evidence status

At initial inspection on 2026-12-01 the Ω-100 evaluation workflow
46719806608 was queued and its artifact listing was empty. No measured
failure or improvement was available. Synthetic regression controls
exercise all policy branches, rehashed false hits, semantic certificate
tampering, incomplete rows and a simulated retry outcome. Those
controls are not historical experimental results. The workflow
generates the original report, diagnosis and optional bounded retries
only by actual execution. No external validation or formal kernel
assurance is asserted.
