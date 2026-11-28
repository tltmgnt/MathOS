# Reversible graph-color domain search

## Verified predecessor
PRs #326 and #329 merged; #329 run 46160060658 passed.
All 191 archived decisions retained. On 56 external instances:
old indexed portfolio 44/56, optimized half 44/56, frozen
extended and optimized extended 45/56 (13 SAT,32 UNSAT),
frozen standalone 41/56, optimized standalone 43/56,
Glucose4 56/56. No paired loss. All 24 random UNSAT solved by
extended portfolios. 0207: 41887 frozen search, 33474 optimized
search, same 20371 replay; 53845 optimized combined still
exceeds 50k, so quota change is causal for this recovery.
Optimized extended total work 2045667 vs baseline 2191610,
solver time 4908.263 vs 4921.371 ms, bytes 38695 vs 37007.
Matched diagnostic proofs equal on all 28 compared cases.
Large AIM frozen search 419210 vs optimized 225810, model
replay 2718, diagnostic 1M only. Still unresolved at 100k.
Ten of twelve external color instances still unknown to portfolio.

## Development experiments (actual connector-side JS)
Retrieved pinned four original flat files, exact structural
recognition, same singleton domain propagation and original-CNF
model check. Static MRV/degree full scan solved all four at
100k: 34114,51862,89238,66458 work (86,93,7,85).
Residual-degree tie-break solved one; least-constraining-value
ordering solved three. Word-charged domain bitset index solved
three (39125,62243,UNKNOWN,79385); extra update charges offset
faster choice. Chose static degree order with early exit on first
two-color domain, not the bitset index. Final JS transcription
counts including recognition, conservative sort charge, undo,
model construction and replay:
flat125-86 29166 steps, 69 nodes, 70 failed branches;
flat125-93 41161, 115, 174;
flat125-7 69006, 203, 341;
flat125-85 51612, 159, 249.
All four SAT witnesses passed original CNF check at 100k.
These are not committed Python or integrated portfolio outcomes.
Only the four original development instances were used.

## Method
Three-bit color domains; a singleton excludes its color from
every adjacent vertex, and newly singleton neighbors propagate.
Empty domain rejects branch, reverse trail restores previous
domains. Minimum remaining values, static degree then vertex
ID tie-break; preordered scan stops at first two-color domain.
Root color symmetry fixes a vertex to color 0, valid for exactly
recognized graph constraints. Original model checked independently.
Exhausted or fully closed search returns UNKNOWN, never UNSAT
without a certificate. No new inference proof rule or claim
of polynomial time. Recursive depth bounded by <=170 groups
under existing n<=512 ingress limit.

## Budget and preservation
Strict shape gate n>=60 and disjoint positive triples covering
all variables, plus old coloring shape gate. First exact old
tabu probe with 50% allocation, then domain probe <=45% of total,
then unchanged projected fallback on remaining budget/time.
Eligible shapes cannot trigger dense ternary indexed route.
All other inputs pass unchanged to the full latest optimized
portfolio. Preserving the first probe is deliberate to protect
the two verified coloring gains. Remaining fallback is smaller;
no general coverage dominance. New full standalone arm measures
domain search without portfolio quota. All stages use original
certificate checker and cooperative budgets; overhead excluded
from work count measured in wall time.

## Frozen follow-up
64 external cases: unchanged 56 plus eight next flat blob IDs
after original twelve, pinned mirror revision. Five arms:
optimized baseline, domain_full, integrated candidate,
optimized_full, Glucose4. 100k /5s overall, same replay audits.
Require zero paired losses, at least one original flat gain
and an integrated domain witness, all 191 archived decisions.
Fresh controls not tuned or executed at development time.
Random tiny graph exhaustive tests, forged model and budget
tests. Existing solver files/tests untouched. No Lean proof
of mutable search; SAT witnesses independently replayed.
Public classic benchmark, not modern industrial coverage.
Integrated evidence pending CI.
