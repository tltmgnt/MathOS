# v17.19 — evidence-trained fallback abstention

## Prior observations

Both #336 and #339 merged, evidence workflows passed.
v17.17 (46163041756), fresh 72 / 28 UNSAT: library 23,
guarded 22, sequential 23, cooperative 23, same identities
for both portfolios; one fresh handoff but no unique success.
Sequential 9,740,117 ticks vs cooperative 10,310,581.
Retrospective 22/27 for both, no cooperative-only gains.
v17.18 (46163542260), fresh 72 / 21 UNSAT: library 14,
guarded 16, all three schedulers the same 16 with identical
17,277,162 ticks vs guarded 207,396 ticks. All 16 successes
were schema successes; fallback added no coverage. Adaptive
changed first retrieval choice on 16 cases but not coverage
or measured work. Retrospective all schedules 22/27,
one raw retrieval beyond schema, identical 13,947,814 ticks.
Neither experiment supports the extra cooperative/adaptive
complexity as a default on these splits.

## Experimental policy

Do not infer SAT from a miss. Instead learn when to abstain from
expensive fallback search, explicitly returning unknown. Retire
v17.18 fresh set to policy training. Regenerate and audit its
report, use adaptive-arm observations that reached the planning
phase. Bucket solely by whether novel units and newly eligible
empty-goal width postings exist. No truth labels or target
family labels are used by the gate. For each bucket require
at least six training observations, zero verified fallback
successes, and positive fallback work to nominate abstention.
The previous report is observed evidence, not a guarantee;
misses, timings and recorded features are not independently
authenticated. Use a new 36-case discovery set (seed 171903)
to test nominated buckets: at least three actual abstentions
in each bucket, no paired loss, no bucket mismatch, and positive
total work savings. Otherwise retain ungated behavior there.

Freeze the selected bucket set before new heldout evaluation
(seed 171904, 72 cases). The new opt-in scheduler argument
skip_buckets does not change default behavior. On both gated
and ungated arms charge one extra tick in planner, including
the empty gate comparator. Prior training lacked this tick.
Do not skip guarded prefix or composite phase. Abstention
has no proof and makes no satisfiability assertion. A gate
may miss UNSAT that fallback could otherwise verify.

## Evaluation

Same frozen repaired compact library and 4M tick/15s/100k
cooperative limits; compare guarded schema alone, ungated
adaptive scheduler, and learned gate on discovery and heldout.
36 + 72 cases, three arms (324 new evaluations) besides
regeneration of upstream training and scheduler evidence.
Register full historical pools through 171803, previous guarded
controls, and the entire discovery pool before heldout selection.
Select 12 discovery and 24 heldout per family with exact
whole-input signed-orbit disjointness against scoped corpus;
public seeds, not external blinding or semantic disjointness.
Report verified coverage, paired losses/gains, abstentions on
reference UNSAT, phase costs and policy statistics. Audit prior
report, snapshot, deterministic training/discovery selection,
manifest, quota arithmetic and positive certificates. Negative
outcomes, features, timing not authenticated; no statistical
guarantee from small bucket sample sizes. No generic solver
fallback, hard process caps, production default change or new
Lean theorem. CI pending. P versus NP unresolved.
