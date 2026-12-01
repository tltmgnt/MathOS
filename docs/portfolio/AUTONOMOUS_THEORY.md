# Evidence-aware autonomous dynamics research (Ω-096)

The autonomous theory engine extends the unified dynamics agenda with
a fixed registry of typed research-goal generation rules. A generated
job is a research question, never an established theorem.

## Promotion rules

| Checked premise | Derived job |
|---|---|
| Continuous polynomial invariant | Differential relation for the invariant |
| Polynomial Lyapunov certificate | Strict stability for each configured power |
| Discrete observable closure | Invariant search on the derived linear map |
| Discrete polynomial bridge | Invariant search on the supplied source map |
| Strict stability with power one and empty residual | Differential relation for the energy |

The last rule requires the exact equality -Lie_F V = beta V, not
merely an inequality. The differential engine independently discovers
and verifies the resulting relation. A strict certificate with a
nonempty residual or power greater than one does not trigger this rule.
Increasing kind ranks ensure acyclic dependency replay and bound depth
to two promotions; unrestricted recursive theory invention is not claimed.

## Interface

Construct problem(roots, rates=..., powers=..., evidence="exact",
max_jobs=128), where roots are canonical unified dynamics jobs.
The default finite rates are 2, 1 and 1/2, and powers are 1 and 2.
AutonomousTheory(memory, problem).step(work_cap=..., check_cap=0)
dispatches one least-recently-served persistent lane. Native singleton
agendas retain their identity as the theory roster grows.

The exact policy requires fresh native symbolic replay. The kernel
policy additionally requires fresh native kernel replay and a positive
checker allowance. Native assurance boundaries remain unchanged:
a ring identity proof does not prove analytic trajectory behavior,
and a closure bridge proof does not prove basis independence in Lean.

A promotion records the parent job digest, premise certificate digest,
child job digest, rule and historical evidence policy. Child jobs are
deduplicated. Multiple origins can be recorded; nonroot dispatch uses
the first recorded origin, freshly replaying the full ancestor chain.
Root jobs do not require a derived origin. replay_dependency independently
regenerates the job from its checked premise. replay also gates the
candidate's native proof by its dependency chain.

A failed or deferred premise does not advance its promotion cursor.
This can block later candidates on that same lane, while other lanes
continue. Capacity is a fixed upper bound on jobs: if an entire
promotion batch would exceed it, no partial batch is inserted.
The cap does not bound candidate or edge counts. Historical edges and
proof flags are not live authority. Under the kernel policy a
quarantined premise blocks descendant dispatch/replay if fresh native
proof replay fails; the exact policy does not claim kernel assurance.

Atomic job/edge insertion and cursor updates permit restart recovery
from native discoveries. Cooperative allowances are shared with
native calls; they are not hard time, memory or coefficient bounds.
Single trusted local writer, no background execution or arbitrary
rule synthesis.

## Regression scope

Two-generation Lyapunov -> strict stability -> differential relation,
all five promotion rules, restart recovery, deduplication, capacity,
wrong rule, zero budget, checker-free policy blocking and optional
pinned Mathlib quarantine controls are registered. Execution remains
pending. No new theorem acceptance, general autonomous mathematical
research or formal proof of the orchestration implementation is claimed.
