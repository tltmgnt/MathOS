# Cycle 037 — Ω-REC-009b2l: exact finite Pareto proof portfolio selection

Main observed at a5dde854717b435872732df49b2ef2cba42ebe46. Parent
#591 exact head 20aeb26fc58c4af9053ed4495c0c98e05b882cea passed eight
observed workflows, including scenario selection 46582664749. Parallel
#594 covers greedy guarantees and stress scenarios; #595 covers
three-arm benchmarking. This module does not duplicate either.

Autonomous recovery #588 exact head 07fd1fe3ed3c1f7bb29629efcaa0c39178df8d52:
dedicated workflow 46581798106 succeeded; benchmark job 142417919955
recorded two successful autonomous recoveries on the controlled
preacquired arithmetic fixture. All/delete initial checker calls
113/159, recovery calls 175/182, preserved leaves 0/1. Both generated
the same replacement record f4482a2c64e0e828de01b604ea017a386ec24a3a3ab41d664dfc6b52763d9902.
Mathlib workflow was still queued at audit. Known-lemma reuse, not
new mathematics. #590 integration and #593/#596 weighted withdrawal
analysis still lack full verification.

New standalone portfolio_pareto module computes the complete set of
nondominated selections of at most k replayed proof roots for a finite
scenario model. Maximize covered scenario weight, minimize the sum of
positive caller-defined costs over the union of transitive record
supports, and minimize the size of that union. The shared-replay cost
is a proxy, not measured checker calls or wall time. Preserve objective
ties; the empty selection is a zero-cost planning option, not a proof.
Dominance requires weak improvement in every coordinate and strict
improvement in at least one. Finite enumeration with incremental
dominance elimination is exact on successful completion because
dominance is transitive. No partial frontier on resource exhaustion.
The combined modeled work is checked before return, not a global
interruptible kernel cap. No new admission, withdrawal or search
mechanism; wrapper freshly replays the existing portfolio.

Four regression methods: independent exhaustive subset oracle for
1680 scenario collections (three weight assignments times 560 triples
of withdrawal subsets); ties, empty choice, budget and malformed cost;
simulated and pinned Lean read-only lifecycle with quarantine. Dedicated
CI extends the verified scenario-selection workflow. No local execution,
new Lean theorem or measured Pareto improvement claim. This uses
weighted scenario coverage, not the separate weighted minimum cut
objective in #593/#596. Reconcile both after verification.

Next: combine verified cut-cost and scenario-coverage objectives with
a measured proof acquisition/replay cost contract, then compare
bounded Pareto-guided candidate acquisition against fixed strategies.
Direct Tab 2 receipt unconfirmed; no novelty or Millennium claim.
