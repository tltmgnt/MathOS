# Focused SAT repair: seed-sensitive AIM recovery

## Verified predecessor
PR #337 merged; run 46163128783 passed. 71/72 external decisions
(39 SAT,32 UNSAT) vs matched baseline 66/72. All 28 graph color
cases solved (8/8 fresh), all 32 UNSAT and 191 archived retained.
Seven eligible controls: both portfolios 3/7, no paired losses;
four unknowns remain (not counted as decisions). 45% domain-first
arm 65/72, including a prior flat loss. Candidate work 1964362
vs 3159603, solver call time 3.868 vs 4.398 s, stored proof bytes
95712 vs 84713. Glucose4 72/72 and 0.756 s solver calls. No
general dominance. Only aim-200-3_4-yes1-3 remains on this corpus.

## Actual development experiment
Connector-side JS on retrieved pinned AIM text, 100000 counted
steps per independent seed/mode (not Python CI). Focused unsatisfied
clause selection, break-score minimization, 45% random move when
best break score positive. Occurrence counts maintained on flips.
Break mode seeds 192914,1,7,42: UNKNOWN (best 10), UNKNOWN (6),
SAT (55617 steps,1196 flips), UNKNOWN (12). Break-minus-make mode
same four seeds: all UNKNOWN (best 10,10,9,8). Seed 7's assignment
independently satisfies all 680 original clauses. One tautological
clause retained in literal-occurrence accounting. Work in committed
version additionally charges initial assignment and cell check.
Seed 7 and 65% allocation are selected AFTER development results,
not a blind prediction. No fresh file executed. No claim of
general SAT search superiority or deterministic polynomial bound.

## Candidate
Deterministic xorshift32, random unsatisfied-clause choice, min-break
score and random walk; original CNF model replay mandatory. Counts
track literal occurrences including duplicate/tautological literals.
Break score is only a heuristic, not a proof. Exhaustion and empty
clause return UNKNOWN. Route gate all active 128-256 vars, density
2.8-4, width 2/3, exclude parity and prior coloring eligibility.
65% probe, previous full portfolio with remaining work/time.
Outside gate, unchanged full previous portfolio. Seed-control arm
uses 192914 at same quota. Fallback budget shrinks; adversarial
tests may expose regressions. No existing solver modified.

## Frozen evaluation
80 external files: original 72 plus all three remaining AIM200
3.4 SAT, first other AIM200 SAT and first four AIM200 UNSAT
by pinned blob ID. The latter controls may be outside gate.
Five arms: baseline, focused_full seed 7, fixed_seed_control,
candidate, Glucose4. Original 100k/5s envelope, audit caps
unchanged, all parse success/no paired losses and known AIM
recovery required. 191 archived plus seven prior controls plus
two new eligible 132-var controls: explicit all-true witness
and added inconsistent four-binary-clause core. Reference labels
not inferred from search. Require no paired control loss, report
unknowns. Random exhaustive soundness tests with duplicate and
tautological occurrences, forged model, quota and seed checks.
Fresh data not tuned. CI pending. No new UNSAT rule or Lean
formalization of mutable search; SAT model replay is unchanged.
No general P vs NP claim or modern industrial benchmark.
