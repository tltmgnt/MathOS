# Evidence-guided domain-first routing

## Verified predecessor
PR #331 merged; run 46161245964 passed. On 64 external instances:
baseline 45/64, candidate 59/64 (27 SAT,32 UNSAT), Glucose4
64/64. Zero paired losses, 191/191 archived. Coloring 16/20
integrated versus 2/20 baseline; standalone domain 20/20.
Fresh eight 6/8 integrated and 8/8 standalone. All certificates
replayed. Candidate work 2520503 vs 2835516, solver call time
2951.925 vs 5402.299 ms, stored proof bytes 69372 vs 38695.
All 32 UNSAT retained. Remaining five SAT: AIM 200-3.4 yes1-3
and flat125-7,76,2,29. This is an allocation gap for the four
color cases, not for AIM. Glucose4 remains stronger.

## Actual independent route-cost diagnosis
Connector-side JS transcription of unchanged ordered domain search
on all twenty previously evaluated flat cases (no new cases used).
All 20 original-CNF SAT witnesses passed. Work totals 733036,
19/20 under 80k, 20/20 under 90k. Individual remaining misses:
flat125-7 69006, -76 73181, -2 63057, -29 86676. This matches
standalone CI coverage, but JS counts are not repository evidence.
No retuning of the search heuristic. Prior 50% tabu then 45%
domain reservation is empirically inefficient on this family.

## New route
On previous strict covering-triples gate, try domain first at 90%
work/time. For unknown, pass remaining budget to bucket CDCL
portfolio (includes tabu and projected fallback); do not repeat
domain. On ineligible input pass full unchanged previous portfolio.
Compare domain-first 45% to isolate allocation from order, plus
full standalone, old portfolio and Glucose4. Reordering also
changes fallback allocation; neither comparison proves universal
dominance. Gate chosen retrospectively; prior twenty now development.
Eight new flat cases next by blob ID selected before execution.
72 external total, fixed 100k steps/5s wall. All input hashes,
serialized proofs, and labels checked as before. Require all parse
success, no paired losses and at least four prior flat gains.
No fresh gain threshold; report all misses.

Archived 191 plus seven new eligible adversarial controls: three
bipartite SAT graphs, three K4-obstructed UNSAT graphs, and one
partial-edge SAT encoding which must fail exact recognition.
Reference labels follow explicit bipartition / K4 argument, not
solver output. Controls gate no paired loss (unknown on both
is not credited); archived gate remains 191/191. Domain SAT-only,
no new inference rule or formal proof of mutable implementation.
No existing code/test modified. CI pending; no integrated claims.
