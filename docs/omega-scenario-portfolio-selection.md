# Cycle 035 — Ω-REC-009b2j

Independent research branch from verified #585 head 3bea80d6b583867c3ed65047fa2edaaee452eb12 (8/8 workflows successful). #587/#589 have incomplete exact-head verification at audit. No main mutation.

Given finite replayed record supports D and explicit weighted withdrawals W, maximize the sum of nonnegative integer scenario weights for which at least one selected support is disjoint from W, with at most k routes. Root IDs are included. The finite objective is weighted maximum coverage. Scenario-level monotonicity and marginal eligibility are two abstract Lean candidates; not a formal proof of executable refinement or the greedy approximation ratio.

Exact mode enumerates subsets in increasing size and lexical order; tied scores select smallest cardinality then lexical order. Greedy chooses positive marginal gains, lexical ties, with an upper bound from all routes. A greedy result can be suboptimal; no probabilistic interpretation or semantic independence. Resource limits fail closed. The checked wrapper freshly replays the existing portfolio before selection; separate per-stage budgets. No theorem admission, new discovery method or quarantine changes. The pure optimizer takes modeled supports, not proof evidence.

Three regression methods cover exhaustive small fixtures, greedy counterexample, validation and resource deferral. Dedicated pinned Lean and Python workflow. No local execution claimed; CI pending. Future work: checked-wrapper lifecycle coverage, source-derived scenario calibration and benchmark comparisons. Reconcile research branches before integration; direct Tab 2 receipt unconfirmed.
