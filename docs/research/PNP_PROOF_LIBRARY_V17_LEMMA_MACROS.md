# v17.15 — hierarchical guarded lemma macros

## Observed v17.13 and v17.14

Both PR #325 and #327 merged and evidence CI passed.
v17.13 (46159517003): 72 new cases, 26 UNSAT. Baseline 15;
12 failure-derived additions 15; 12 success-derived additions 17
(two mixed gains, no baseline losses). Offline resolution verified
all three unresolved UNSAT development inputs, but their extracted
fragments did not improve fresh coverage. All three arms 0/7
ternary UNSAT. This does not support preferential learning from
failure sources on this split.
v17.14 (46159848428): 72 new cases, 30 UNSAT, all three arms
verified the same 18. Guards 314 -> 301 replay-only -> 275 repair;
repair accepted 11 proof repairs and certified all 51 guards
inclusion-minimal, compared with 40 replay-only. Steps 248 -> 238;
work 11,694,865 -> 10,975,027 (~6.16% less), aggregate runtime
6.330 -> 6.365 s (no observed runtime benefit). All arms 0/9
ternary UNSAT. Narrower logical prerequisites alone did not extend
coverage on this sample.

## Method

Given a verified producer A with wide (at least ternary) guards
and unit or binary conclusion L, and a verified consumer B whose
guard contains a unit or binary clause P, enumerate signed injections
mapping L exactly to P, including compatible variable overlap and
densely introduced fresh variables. Form a macro with guard
image(A.guards) union (B.guards minus P), and proof image(A.steps)
followed by B.steps. The conclusion remains B's. This follows
ordinary entailment composition; no new inference rule. Mandatory
RUP and independent replay under negation of the conclusion check
every candidate. Each discharge removes one narrow prerequisite
without introducing another. The goal is to permit transfers on
pure ternary inputs that previously required intermediate units
or binary clauses before retrieval.

Bound support to nine, guards to 48, steps to 64. Two levels:
level one uses original producers/consumers; level two uses original
producers and level-one consumers. At most six additions and 2048
alignment attempts per level. Use exact signed guarded-orbit
deduplication when complete, otherwise the existing structural key.
Keep all original templates and order; new IDs append. Store
producer/consumer IDs, signed alignment, discharged premise, level,
guard counts and hash. This is a bounded, greedy enumeration;
no completeness, optimal macro order or general polynomial claim.
A pure-wide macro is not guaranteed to match a fresh pure 3-CNF.
If no eligible producer or alignment exists, the arms may coincide.

## Evaluation

Rebuild the v17.7 training-only expanded library, compact and
repair using v17.14, freeze it as common baseline. Compare baseline,
baseline plus level-one macros, baseline plus both levels.
Same original retrieval and cooperative 4M ticks/15s/100k cells.
No online resolution fallback, no target-dependent macro synthesis.
72 orbit-disjoint targets, seed 171503, 24 per family, 216 paired
evaluations; screen against declared historical corpus and entire
earlier orbit pools (171203,171303,171403). Separate offline build
cost, macro use, paired coverage, work, time, library size and
wide-only counts. Audit regenerates refinement, macros and manifest,
replays all positive target recipes and checks provenance. Does not
authenticate negative results or timing. Public seeds, whole-input
signed orbits not semantic or local-substructure disjointness.
Tests include explicit narrow-premise discharge, forged alignment
and two-level hierarchy. No new implementation-level Lean proof,
no production defaults changed. CI pending. P versus NP unresolved.
