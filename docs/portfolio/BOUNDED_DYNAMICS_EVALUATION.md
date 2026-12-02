# Bounded autonomous dynamics evaluation (Ω-100)

## Frozen public developer protocol

This is a source-defined protocol registered before any observed
execution in this cycle. It is not an independently preregistered
held-out evaluation. The five cases and expected outcomes are public
developer fixtures; no broad effectiveness or novel theorem claim.

| Case | Predeclared targets | Negative controls |
|---|---|---|
| Nonlinear energy cancellation | Lyapunov, strict power 1, energy relation | strict power 2 |
| Cubic dissipation | Lyapunov, strict power 2 | strict power 1, energy relation |
| Conservative oscillator | Lyapunov, energy relation | strict powers 1 and 2 |
| Unstable linear growth | none | Lyapunov, strict powers 1 and 2 |
| Growing derivatives | none | differential relation |

A target is a semantic match to the fixed field and observable, not
just a candidate of the same kind. Negative controls are scoped to
the specified field, observable and certificate template. Failure to
find a certificate is not a refutation or proof of nonexistence.

## Matched arms

- static_roots: unified agenda receives only the original root jobs.
- autonomous: same roots, typed promotion and fresh exact evidence gates.
- static_seeded: unified agenda receives the roots plus manually supplied
  valid base Lyapunov certificates and downstream stability/observable
  jobs where available. This is a privileged-information reference,
  not an equally informed competitor.

The root-only arm is a structural ablation: it cannot invent new
goals, so missing downstream goals are expected. The seeded reference
shows the cost of scheduling explicit downstream tasks with extra
input information. Scheduler overhead and workload composition differ;
these are not isolated comparisons of a single algorithmic factor.

Each arm uses an empty theorem-memory database, 100 outer dispatches,
100000 cooperative work units per dispatch, zero kernel checker calls.
Five cases times three arms means 1500 planned dispatches. The rate
roster is 3, 2, 1, powers 1 and 2, maximum autonomous roster 16.
Each native candidate is exported and reproduced through the portable
exact route and checked by the developer polynomial oracle before it
can count as a target hit. Promotion edges are freshly replayed.
Post-search replay has its own 100000 work cap per operation, and
charged replay work is reported separately; oracle computation is not
included in the cooperative count. Seeded input preparation is not
charged to search. No peak memory, CPU time or hard resource guarantee.

## Run and evidence

    python -m unittest discover -s tests -p 'test_bounded_dynamics_evaluation.py' -v
    python -m mathos.research.bounded_dynamics_evaluation --output report.json

The deterministic report includes protocol and digest, all 15 arm
rows, observed native/theory status counts, candidate envelopes,
reproduction outcomes, fresh dependency outcomes, target hits,
unresolved targets, negative-control hits, search and replay charges,
and aggregate summaries. No missing target is silently removed from
the denominator. A fatal exception fails the CI job rather than
fabricating a complete report. The dedicated CI workflow checks out
the exact PR head, runs controls, executes the protocol and uploads
the report with its source SHA and Python version on success.

Primary endpoint: seven predeclared target slots per arm (case-specific
labels); secondary endpoints: negative-control hits, invalid or
deferred candidate outcomes, dependency outcomes and cooperative cost.
Report raw counts, not statistical significance on five designed
fixtures. No outcome or performance prediction is stored as observed.

At initial inspection of Ω-100, all eleven listed pull-request
workflows on #683 were queued, including integrated and pinned Mathlib.
No local execution, independent unseen validation or acceptance
promotion is asserted. R16/R17/R24 remain partial and R15/R18 blocked.
