# Unified polynomial dynamical systems (Ω-095)

A typed orchestration interface for existing autonomous rational polynomial
maps and vector fields. Native schemas and assurances remain distinct:
a discrete first integral satisfies P(F(x))=P(x), while a continuous
first integral satisfies Lie_F P=0.

observable_action(system, polynomial) selects pullback P∘F for maps or
Lie_F P for vector fields. This is a common interface, not an identification
of the operators or a flow-to-map conversion.

## Native jobs

job(kind, inputs) validates and binds one native problem. Supported tags:

- discrete_invariant: polynomial map
- continuous_invariant: polynomial vector field
- discrete_bridge: {"target": map, "source": homogeneous linear map}
- discrete_closure: observable_closure.problem(...)
- differential_relation: differential_relations.problem(...)
- lyapunov: lyapunov_synthesis.problem(...)
- strict_stability: nonlinear_stability.problem(...)

The ordered roster defines the agenda digest. No automatic invention of
systems, observables, rates, or bridge endpoints. Strict stability jobs
currently require a caller-supplied valid base Lyapunov certificate;
automatic dependency promotion is not provided.

## Scheduling and verification

UnifiedDynamics(memory, jobs).step(work_cap=..., check_cap=0)
dispatches one round-robin lane: native discovery, stream harvest,
or proof. Native work and replay share nested cooperative allowances.
The default zero checker grant preserves symbolic-only operation.
The agenda rotates before native dispatch to avoid starving other lanes.
A zero outer work allowance leaves the cursor unchanged.

Streaming engines commit candidates independently; a durable sequence
cursor harvests one candidate at a time with fresh native verification.
Terminal native engines replay their completed certificate when called
again, recovering a missed agenda insertion after interruption. Agenda
candidate insertion and harvest or terminal state updates are atomic.
Duplicate envelopes are deduplicated by exact digest. Deferred proof
attempts rotate by last-turn order; proved/rejected flags are historical.

envelope(job, native) binds the job digest and kind. verify(job, envelope)
dispatches the native verifier, rejects cross-kind/identity mismatches,
and checks finite-template membership for Lyapunov and stability jobs.
prove(memory, job, envelope) first repeats exact verification, then calls
the native kernel route. replay(job_id, candidate_id) recomputes the
native proof rather than trusting a historical proved flag. Native
proof status and scope are preserved; a bridge kernel proof does not
certify basis independence, and stability ring identities do not
constitute an analytic trajectory proof.

Single trusted local writer; no background execution or hard memory,
wall-time or coefficient-bit-size bounds. Native checkpoint integrity
assumptions are unchanged. A rejected corrupted stream item is not
silently skipped. Unbounded discovery lanes need not terminate;
finite exhaustion is not a refutation. No cross-system theorem transfer
beyond native bridge discovery, general dynamical-system classification
or autonomous theory invention. Existing invariant_agenda transfer
engine is separate and unchanged.

Regression source covers all seven lanes, typed operator dispatch,
wrong-kind and template rejection, zero budget, restart and recovery of
preexisting native candidates, duplicate rejection and optional pinned
kernel quarantine replay. Tests registered, execution pending.

Next Ω-096: autonomous theory construction with typed dependencies and
evidence-aware promotion of derived research jobs.
