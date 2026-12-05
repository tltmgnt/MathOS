# v17.18 — protected-reserve inference scheduling

## Motivation

PR #336 (v17.17) remains open; evidence run 46163041756 was in
progress at inspection. No result assumed. This branch uses
merged v17.16 and the v17.14 repaired library independently.
v17.16 reported 21/27 fresh UNSAT for guarded reasoning vs
17/27 finite retrieval; one library-only ternary case remained.
The question is how to allocate a bounded search budget across
schema and retrieval routes without starving alternative search
or final original-input proof replay.

## Scheduler

All three scheduling policies share the same prefix, schema,
feature and library phases. A local quota wrapper charges every
successful tick directly to the parent, including unsuccessful
phases. One shared deadline and cooperative cell limit; no
separate wall-clock guarantee or hard process memory cap.
Protect floor(initial ticks / 8), at least one, from all search
phases. Prefix and composite each receive at most one eighth
of initial ticks. A prefix exhaustion discards that partial
prefix and proceeds on original input if budget permits. The
schema phase uses verified prefix if available. On miss, compare
original and augmented width postings and count novel units.
Charge identical feature calculation in all policy arms.

Raw-first and augmented-first are static order baselines.
Adaptive orders augmented retrieval first only when a derived
unit unlocks at least one additional empty-goal template under
the existing width posting filter; otherwise raw first. This
is a heuristic, not a prediction of a successful match.
If no prefix is available use only raw retrieval. Split
remaining search ticks equally among remaining routes, letting
unused ticks flow to the next route. All proofs reconstructed
against original input, using the protected reserve plus unused
search ticks. A replay exhaustion yields unknown; the reserve
does not guarantee replay completion. No generic solver or
persistent target learning. A route may be truncated even if
standalone retrieval would have succeeded. No learned policy
or post-hoc parameter selection.

## Evaluation

Rebuild and freeze the same repaired compact 51-template
library as v17.16. Five arms: standalone finite retrieval,
standalone guarded schema, raw-first, augmented-first and
adaptive scheduling. Shared 4M tick / 15s / 100k cell cooperative
limits per arm, independent RUP and truth oracle separately
timed. 72 new orbit-disjoint cases seed 171803, 24 per family;
screen against scoped historical corpus including complete
earlier pools through 171703 and guarded controls. Reuse the
72 v17.16 selected fresh cases as retrospective only.
720 planned arm evaluations. Measure paired gains/losses,
search phase work, chosen routes, replay cost and verified
coverage. Audit recomputes source lineage and selected split,
checks quota arithmetic and positive recipes. It does not
authenticate negative outcomes, recorded feature values,
timings or search completeness. Tests for quota isolation,
feature-driven order, valid/forged proof, SAT twin and exhaustion.
Public seeds, not external blinding; orbit separation is not
semantic or substructure separation. No new Lean implementation
refinement, production default changes or unrestricted theorem.
CI pending. P versus NP unresolved.
