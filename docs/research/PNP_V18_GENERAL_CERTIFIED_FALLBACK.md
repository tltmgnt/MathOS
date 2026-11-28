# Phase 13 — general certified fallback

## Verified predecessor

PR #328 was already merged into main when inspected (64ec3e42b1a08c9b51469cc92db6f3ac54f823cf). Its run 46159887315 passed both evidence (141024633863) and formal (141024634132); all twelve named existing abstract lemmas were axiom-free. Downloaded artifact 15269194258 (710539 bytes), SHA256 34a8db84958f50f2860a9bfb7fd9200d44d0980821ddccc3c11103f593a4b000; ZIP CRC and all ten JSON hashes verified. Separately reran all five standard-library-only predecessor audits; exact equality with archived audit JSON objects. Phase 12 confirms 226/350 certified decisions, 455 positive comparative certificate occurrences and 350 reference labels. No merge performed here.

## Integration and scope

Base main 59f481c9c02e0b7cd330c8310b00d7880074ef5f contains the newer bucket CDCL implementation. The new experimental router uses unchanged bucket CDCL search plus indexed RUP replay as its final route. It first runs the previous quick empty/opposing-unit detector, then charges a raw clause-width histogram to a separate routing probe. The histogram estimates whether any rectangular library record might fit (not a complete normalized classifier; redundant literals and duplicates may distort it). It is a heuristic only, never proof evidence. If positive or exhausted, try Hall with remaining allowance, otherwise skip Hall. Then allocate a quarter of the current remainder to propagation/signed Horn, a quarter of the new remainder to the affine subsystem, and all remaining allowance to bucket CDCL. Quick and screening are each capped at 10% of total. Hall retains its existing internal allocation. Hall can still exhaust the global quota, and a successful standalone CDCL run can fail after structural probes. No scheduling dominance guarantee.

Every positive route checks the original target. A RUP addition C is sound because unit propagation from existing clauses plus the negations of all literals in C derives contradiction, hence existing clauses entail C. By induction every checked addition is implied by the original formula; final empty addition proves UNSAT. SAT is a directly verified original-clause model. A separate full-scan unit-propagation verifier, not the indexed watch structure or CDCL trail, independently checks each RUP step. Exhaustion never earns credit. No new inference rule, no polynomial-time bound, no code-to-Lean refinement proof. All routes remain opt-in research code.

## Frozen experiment

350 exact archived phase-12 formulas plus 36 new mixed-width synthetic formulas (seed 191303; n=8,10,12, six SAT and six UNSAT at each size; four clauses per variable, widths drawn from 2,3,3,4). New cases were selected by independent truth-table labels without scoring any arm on them, exact normalized overlap with the archive excluded. Policy module was committed before the new manifest was scored; manifest and library digests were computed and pinned before scoring the fresh cases. An exploratory run on the 350 archived cases had already been conducted; this is development, not a blind third-party or signed-orbit-disjoint holdout. Manifest 154ef69ad590c1da9d29e7d958ecf57f1c8e0f5df8c6a505f6e53c35a122307e; library 38183b12d698ccb6d4467b33a45dfc4620de6931d446b2ca69ace216848ffdf4.

Three arms: previous multi-family, current-main standalone bucket CDCL (not the full bucket portfolio), and hybrid. Common 25000 cooperative steps, 1.25 cooperative seconds, one CPU affinity, 512 MiB RLIMIT_AS, three-second RLIMIT_CPU and parent three-second response poll. Rotated execution order, no process-resource outcomes. Heterogeneous reported work units are not CPU instruction counts; parent wall measurements include process startup and transfer. No industrial performance or end-to-end dominance claim.

Local git clone still unavailable due to DNS. Local copies of exact new module/probe/audit match Git blobs 895e77e7df6b33cc18bdb429cd0d7f444b5bb857, 98e681bfd5192c51db3a0950b33fafef777b42b6, 4b83210ff75e1d6c5c6aea9e3a00082e14a6847b after import-path adjustments. Bucket proposer and indexed replay match main blobs 70820d17db6556f79c1a13d4829573fe1046a7e5 and 9a0afad9849507d4b0f50449f18c2f8baf3f69b9. Local dependency slices used for validate/Budget, original-clause normalization, MAX_ADDITIONS and model checking; the unused default CDCL proposer and full-scan repository replay binding are fail-closed stubs, not invoked. Independent standalone audit does full-scan RUP. This is not a full package checkout; full-package CI required. Local exact-source adjusted probe repeated twice (the first run before adding already-computed digest assertions), same decisions and work totals.

## Actual local results

| Stratum | Cases | Multi | Bucket | Hybrid |
|---|---:|---:|---:|---:|
| Related Hall UNSAT | 120 | 120 | 49 | 120 |
| Ambiguous UNSAT | 30 | 30 | 18 | 30 |
| Deletion SAT | 60 | 0 | 46 | 36 |
| Nonmatching SAT | 40 | 0 | 40 | 40 |
| Unit UNSAT | 40 | 40 | 40 | 40 |
| Signed Horn | 20 | 20 | 20 | 20 |
| Affine | 16 | 16 | 11 | 16 |
| Random3 | 24 | 0 | 24 | 24 |
| Fresh mixed width | 36 | 1 | 36 | 36 |
| Total | 386 | 227 | 284 | 362 |
| SAT | | 19 | 134 | 124 |
| UNSAT | | 208 | 150 | 238 |
| UNKNOWN | | 159 | 102 | 24 |
| Reported work | | 2935118 | 3488693 | 2903911 |

On original 350, hybrid 326/350, recovering 100 of 124 unknowns and losing no prior positives. Overall 135 additional decisions relative to multi, no losses; relative to bucket standalone, 88 gains and ten losses (all ten deletion SAT), net +78. All 238 UNSAT and 124/148 SAT certified. Remaining 24 are all deletion SAT; bucket search exhausted in 22, indexed replay in two. The standalone bucket arm solved ten of those 24; the other fourteen were unresolved by all three arms. The hypothetical union is 372/386, NOT an integrated result. All 36 fresh cases were solved by bucket alone and hybrid, so no hybrid coverage advantage on fresh cases; work 29105 vs 251235 (8.63x), substantial routing overhead. Total reported hybrid work 1.06% less than multi and 16.76% less than bucket, largely due to structured archive. Aggregate parent wall seconds in last local run: multi 1.870570, bucket 2.400075, hybrid 2.002119; short, host-dependent measurements with process overhead, not a robust timing study. Do not claim unconditional superiority.

Independent audit checked all 1158 arm reports, 873 positive certificate occurrences (227 multi, 284 bucket, 362 hybrid), 1458 RUP additions (1360 standalone and 98 hybrid), all 36 new labels by exhaustive assignment enumeration, linked all 350 archived references to predecessor replay, gate decisions and shared quota arithmetic. Five corrupt controls rejected: truncated RUP, invalid SAT model, false gate result, inflated route quota, and false empty-clause addition on a satisfiable unit formula. No mathematical discrepancy detected. Negative outcomes and reported expenditures are not authenticated by certificate replay.

## Gates and outstanding obligations

New CI regenerates/audits all predecessors, uses pinned manifest/library, compares full-package arms, checks independent RUP and all other certificate types, hashes twelve JSON artifacts, recompiles fourteen existing abstract Lean lemmas (including conflict resolution/discharge). New CI results pending at submission; local Lean not installed. No existing verification gate weakened. No production route changed. Remaining deletion SAT misses motivate a separately frozen allocation/routing ablation, not rewriting these scores. External independently selected evaluation, full current-main portfolio comparison, statistically robust timing and implementation correspondence remain outstanding. P versus NP remains unresolved.
