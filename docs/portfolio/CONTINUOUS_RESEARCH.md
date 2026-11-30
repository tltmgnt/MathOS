# Continuous adaptive research

The bounded Millennium workflow is a reproducible regression suite, not the
research scheduler. The separate coordinator has no fixed application-level
number of research actions, rounds, conjectures or provider attempts. It is
operator-run, not a GitHub-hosted infinite job. A finite reviewed tactic grammar,
individual kernel/provider timeouts, storage and machine limits still apply.
Search is incomplete and may never resolve a conjecture.

## Start and resume

Use an exact UMIR proposition in `goal.json` and a configured pinned Mathlib
checkout. Replace the example paths with local paths.

```sh
python -m mathos.research.continuous_research --db research.sqlite --mathlib-root /path/to/mathlib submit Navier-Stokes weak_compactness goal.json
python -m mathos.research.continuous_research --db research.sqlite --mathlib-root /path/to/mathlib run --actions 20
python -m mathos.research.continuous_research --db research.sqlite --mathlib-root /path/to/mathlib run
```

Omit `--actions` to continue until every conjecture is resolved or blocked, or
until interrupted. Reopen the same DB to resume. `status CLAIM_ID` returns both
exact task IDs and current replay status; `history CLAIM_ID` streams committed
scheduling events. Failed attempts never prove falsity. A checked negation is
a refutation. Revoked evidence reopens the conjecture. A crash may repeat the
last uncommitted action; proof records are content-addressed.

The scheduler fairly rotates between conjectures, proof and refutation targets,
and local/provider attempts. Local sessions retain adaptive priorities and
recursive proof frontiers. Exhaustion of one round starts another, so an
unresolved goal may run indefinitely. Use an action budget or interrupt;
the default one-second delay avoids tight retry loops.

## Structural abstraction

Register an exact reviewed domain graph with `domain domain.json`, then use
`run --theory`. Checked positive or negative results become members of the
existing persistent TheoryDiscovery frontier, which attempts scoped structural
generalization and independently checks specialization edges. This is not
arbitrary semantic conjecture repair or an unrestricted definition generator.

## Live proposals (explicit opt-in)

Set the existing MATHOS_PROVER_ENDPOINT, MATHOS_PROVER_MODEL and provider secret
as described in COMPETITIVE_RESEARCH.md, then append `--live` to run. Live
proposals are structured, goal-bound and independently replayed; no raw Lean
source is executed. This sends formal goals to the selected provider and may
incur charges. Start with `--actions 20 --live`. An unlimited live run can incur
unlimited charges until stopped. No keys, network requests or live performance
results are part of CI.

## Distributed workers

Use the positive or negative job ID returned by status with the existing
research_acceleration_cli signed-request, signed-solve and signed-accept
commands. Use separate worker SQLite databases, distinct pre-shared keys and
operator-managed transport; never share the coordinator DB over a network.
Only one central writer may run at once: stop the coordinator at an action
boundary before importing results or editing its agenda. The central import
checks the signed nonce and independently replays the portable proof against
the exact target. Worker leases are finite for security, not a total research
budget. There is no automatic remote provisioning or live service deployment.

## Assurance

The bounded CI workflow remains unchanged. New finite regression controls run
in pinned theorem CI, including signed worker replay. Nothing here certifies a
Millennium Prize result or general proof-search completeness. A checked
subgoal is not automatic closure of a canonical problem.


## Optional managed worker candidate

See [managed worker exchange](MANAGED_WORKERS.md) for the registry, signed
bounded leases, rotation/revocation and operator-controlled portable exchange.
The legacy v1 interface remains unchanged. This is not a deployed service or
actual two-host acceptance; never use legacy commands to bypass managed policy.


## Optional local worker supervisor candidate

See [worker execution supervision](WORKER_SUPERVISION.md) for bounded Linux
operator runs and sanitized per-run outcomes. Managed-mode support requires
separate reconciliation with #538. This is not a remote service or OS sandbox.
