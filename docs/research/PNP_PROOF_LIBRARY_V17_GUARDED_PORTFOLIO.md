# v17.17 — guarded schema to finite library handoff

## Prior evidence

PRs #330 and #332 merged, evidence CI passed; #332 formal CI also
passed. v17.15 (46161742576) admitted six pure-wide level-one
macros, zero level-two (no narrow prerequisites left to discharge).
Fresh 72, 25 UNSAT: baseline 21, macro library 22, one ternary gain
and no losses; work 10,215,848 -> 12,561,176 (~23% increase).
v17.16 (46161476095) fresh 72, 27 UNSAT: finite library 17,
composite and one-wave each 19, guarded paths 21, two unique fresh
ternary refutations, one library-only ternary refutation. Guarded
work 230,355 vs library 12,069,663 ticks; observed search/replay
0.136 vs 12.402 s. On eight synthetic controls (four UNSAT),
guarded verified all four, wave one, other baselines zero. These
are scoped finite results, not a universal algorithm or speedup.

## Controlled handoff

Use identical guarded prefix and composite tail phases in both
portfolio arms. On a schema miss, sequential retrieval starts
from the original clauses, cooperative retrieval starts from
original plus verified guarded consequences. If no prefix exists
both arms use raw retrieval. The handoff recipe stores the
guard records and signed library transfers; the verifier
reconstructs the prefix from original conditional paths, checks
the library proof on the augmented input and replays the combined
proof against the original. All phases including final replay
use one shared cooperative budget; if a phase exhausts it,
return unknown. No target admission, generic resolution fallback,
recursive conditioning or SAT decision. Handoff may alter
matcher order or consume transfer limits and can lose coverage.
No reserve quota or fallback to raw retrieval after handoff miss.

Test a constructed mixed-width input whose guarded-path prefix
derives a unit, exposing a guarded ternary contradiction known to
a custom library; neither isolated route nor sequential route
refutes it under the chosen mechanism. Test missing prefix,
forged embedding, SAT twin and budget exhaustion. This is a
mechanism control, not empirical generalization evidence.

## Evaluation

Reconstruct and freeze the same 51-template repaired compact
library used in v17.16. Four arms: standalone library, standalone
guarded schema, sequential portfolio, cooperative handoff.
72 new orbit-disjoint cases seed 171703, screened against the
declared corpus including whole earlier candidate pools through
171603 and prior guarded controls; 72 prior v17.16 cases are
retrospective only. 576 arm evaluations, shared 4M ticks/15s/100k
cell budget per arm, independent RUP and exhaustive truth oracle
separately timed. Measure paired gain/loss, unique cooperative
coverage, routes and work; do not credit handoff usage as proof
of necessity. Audit source admission, compaction/refinement,
split and positive recipes, plus attempt arithmetic. No
authentication of negative outcomes, timing or search completeness.
Public seeds, scoped whole-formula orbit separation, not external
blinding. No new Lean implementation refinement or hard process
caps. No production default changes. CI pending. P versus NP
remains unresolved.
