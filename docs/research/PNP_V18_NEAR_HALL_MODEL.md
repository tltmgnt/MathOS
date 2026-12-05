# Phase 14 — near-clique Hall SAT-model recovery

## Verified predecessor

PR #333 was already merged when inspected (c38b5a214767808de97236cb1e8f12966ae25253). Run 46161549068 passed evidence and formal jobs; logs confirmed all fourteen named existing abstract Lean lemmas axiom-free. Downloaded artifact 15270471786 (908544 bytes) matched SHA256 c009e37525efd28a2f08c2e3c2cd161c343177c8e04d4510ac7baa7bcf9e4c6c. ZIP CRC and all twelve JSON digests checked. Separately reran all six standard-library-only predecessor audit scripts and reproduced every archived audit object exactly. In particular, phase 13 had 362/386 decisions, 238/238 UNSAT, 124/148 SAT, 873 comparative positive certificate occurrences and 1458 checked RUP additions. The 24 unknowns were all satisfiable deletion cases. New branch based on main 60ac1efbdf5a1e9c5f276f52e023820e2841d606 (which includes newer lemma-macro research). No merge performed here.

## Restricted mathematical model construction

Recognize a normalized CNF with variable-disjoint required groups (width >=3), and binary clauses containing only negations of consistently oriented choice literals. Variables outside the groups have consistent orientation in all binary clauses and can be set false in that orientation. No unit or empty clauses accepted by this recognizer. The binary conflict graph on group literals must have connected components which are cliques, except possibly one component missing precisely one edge. For a missing edge splitting a two-vertex clique into two singleton components, the ordinary clique case applies.

A satisfying assignment can be reduced to exactly one chosen true literal per group by turning other oriented literals false, which cannot violate negative binary constraints. For every clique component, at most one chosen literal can occur; for a clique minus one edge, at most two chosen literals can occur, and if two occur they must be the endpoints of the unique missing edge. Therefore an assignment exists exactly when one of two cases holds:
1. A bipartite matching covers all required groups using distinct components.
2. The two missing-edge endpoints belong to distinct groups, are chosen, and a matching covers all remaining groups using distinct components other than the exceptional component.

Each matching can be computed by augmenting paths; component recognition and missing-edge enumeration are polynomial on explicit inputs, and matching is polynomial (at most two searches, O(gE) augmenting-path traversal for g groups and E group-component edges). This is a complete model-construction procedure for the recognized class absent resource exhaustion, NOT a decision procedure for arbitrary CNF. This implementation intentionally returns only SAT or UNKNOWN; it never infers UNSAT from matching failure, recognition failure or exhaustion. Every produced assignment must be checked against the original CNF inside the same meter. This is a standard restricted matching argument, not a new general complexity theorem.

The experimental portfolio retains all phase-13 routes and gates. After an eligible but unsuccessful Hall attempt, add the model constructor with 80% of the remaining work/time allowance; unused allowance carries forward. No change to total budget or previous solver files. The new route is skipped when the existing raw-width Hall gate is false, so portfolio-level coverage is not guaranteed even throughout the recognized class. It can add cost on other families, and Hall exhaustion can still preclude it. Scheduling choice was designed after inspecting the 24 archived failures, not preregistered.

## Actual local paired execution

386 exact downloaded archived targets, same frozen library/manifest, same 25000 work-unit / 1.25-second cooperative allowances, one CPU affinity, 512 MiB RLIMIT_AS, 3-second RLIMIT_CPU and parent response poll. Two arms rerun in alternating order, 772 isolated process executions, no process-resource outcomes. Exact local baseline reproduced the previous decision and work totals. New source hashes after undoing only import-path adjustments:
- near model 98e8d3cc7b7167814bed4da334b14a334b94c2ab
- portfolio 61d6b03c9ac3b621eacd91bae630abfa35468481
- probe 7b87500ccef2b0fcb7c3581cb2b016f373d02ad1
- audit 91a98d1d20071b6b565a13848e3d5ce94336e196

Local execution used the same phase-13 source-matched bucket/affine modules and limited dependency slices (not a full package checkout); full-package CI still required.

| Metric | Baseline | Near-Hall portfolio |
|---|---:|---:|
| SAT | 124 | 148 |
| UNSAT | 238 | 238 |
| UNKNOWN | 24 | 0 |
| Certified | 362 | 386 |
| Reported work | 2903911 | 2658089 |
| Deletion SAT cases | 36/60 | 60/60 |
| Deletion SAT work | 910111 | 616664 |
| Mixed-width work (36 cases) | 251235 | 294388 |
| Signed Horn work (20 cases) | 46157 | 50629 |

All 24 prior unknowns recovered, no previous decisions lost, all 60 deletion cases now directly certified by the new route. Work 8.46% lower overall and 32.24% lower on deletion SAT. But mixed-width work 17.18% higher than the prior portfolio (which was already substantially more costly than standalone CDCL on this family), signed Horn work 9.69% higher. Aggregate parent wall times in the paired local run: baseline 2.923858851s, candidate 3.019193850s (3.26% higher); no timing speedup claim. Work counters are heterogeneous proxies, not CPU instruction counts. These results concern a targeted archived regression, not external generalization.

## New independent oracle controls

Seed 192409, 1000 signed small formulas (n=6,9,12), 600 constructed within the recognized class with clique conflicts and optional single deletion, 400 further clause removal/addition perturbations. Exhaustive bitset reference in probe and independent enumeration of all assignments in separate audit. Recognized: 565 SAT models, 35 UNSAT controls left UNKNOWN, no resource exhaustion or mismatch. Perturbed: 77 SAT models, 226 SAT left UNKNOWN, 97 UNSAT left UNKNOWN. All 642 exported models checked directly. No incorrect positive. Three quota boundaries (1 and 376 units withheld model, 377 units verified) passed. Separate tamper audit rejected a non-Boolean model entry, inflated route quota, and a model falsifying a unit clause.

The standard-library-only audit imported no solver modules; replayed 748 comparative positive certificate occurrences (362 baseline,386 candidate), 196 RUP additions, 642 additional model certificates, 1000 exhaustive new reference labels, original archived reference linkage and nested shared quota arithmetic. No mathematical discrepancy. It cannot authenticate actual runtime/expenditure or negative search completeness. These new controls test the scoped model constructor, not blind portfolio dominance.

## Gate and remaining obligations

New workflow regenerates and audits all predecessor reports, runs the paired portfolio and 1000 controls, independent replay, fourteen JSON integrity hashes, and reruns fourteen existing abstract Lean checks. New CI pending at submission; no local Lean available and no new formal proof of implementation correspondence. No production replacement or gate weakening. The targeted 386-case corpus is now saturated locally; further optimization against it alone is not compelling evidence. Freeze this candidate and seek independently selected external cases, including nonmatching SAT/UNSAT, larger near-clique controls and unrelated industrial CNF; compare full current-main portfolios and compiled baselines with common hard process limits and repeated timing. Do not treat this development score as unrestricted SAT completeness, a polynomial bound for SAT, or a P versus NP result. P versus NP remains unresolved.
