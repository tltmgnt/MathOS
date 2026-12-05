# v17.16 — length-parameterized guarded implication paths

PR #330 (v17.15) was open; evidence run 46161234176 queued
at inspection. No result assumed; independent branch from main.
v17.14 verified 18/30 fresh UNSAT, 0/9 ternary; proof repair
reduced counted work but not runtime. Repeated ternary failures
motivate a parameterized schema rather than further finite growth.

## Schema

For a literal g, restrict the original CNF by assuming g false:
drop satisfied clauses containing -g, delete g from other clauses,
keep only unit/binary residual clauses (including empty). This
subformula need not be equivalent to the entire restriction.
If it has opposite implication paths for a pivot p, the original
formula entails g. Lift the v17.3 path additions (-p), (p), ()
to (g or -p), (g or p), (g). Each addition is RUP against the
original formula; independent edge membership and RUP replay
are mandatory. If the residual has an original empty clause,
g is already an input unit or the input already contains empty;
the path schema skips that case and leaves it to the composite tail.
All successful guard records are checked against the original
formula, not each other's results. Try at most 64 signed guards
occurring in original ternary clauses, by descending occurrence,
one nonrecursive wave. Compose lifted prefix with v17.5
unit propagation/binary reduction/path tail. Never conclude SAT
on a miss. This is a standard conditional 2-SAT / failed-literal
reasoning pattern, not a novel theorem or general SAT algorithm.

Lean checks abstract length-independent guarded path composition
and opposite-path implication (explicit pivot excluded middle,
no axioms); it is not a formal refinement of the Python checker.

## Evaluation

Freeze the v17.14 repaired compact expanded library as a finite
baseline (training-only provenance). Compare original finite
retrieval, v17.5 composite alone, v18 one-wave width<=2 resolution
prefix plus composite, and guarded paths plus composite. One-wave
resolution uses original clauses only. Shared cooperative 4M
ticks/15s/100k cells in each arm, including final replay, with
independent RUP and truth oracle separately timed. No generic
resolution fallback or target-dependent library admission.
72 fresh orbit-disjoint inputs, seed 171603, 24 per family, screen
against prior corpus plus full candidate pools through 171503.
Eight separately labeled synthetic controls: pure ternary pairs
of guarded contradictory binary chains of length 2,3,8,32 and
SAT twins (one missing edge); up to 127 variables. Independent
full restriction of controls at variable 1 followed by legacy
two_sat reference; no discarded wide residuals in that reference.
Controls are by construction, not random or externally blinded
coverage evidence. 320 total arm evaluations. Report guard
checks, units, prefix size, paired gains/losses and costs.
Audit checks frozen source lineage, orbit manifest, control
identities/reference and all positive recipes. It does not
authenticate misses, timings or completeness of search.
Randomized soundness, malformed witness, resource and length
controls added. No default changes, hard process caps,
unrestricted generalization or P versus NP claim. Pending CI.
