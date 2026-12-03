# Topological gap analysis: independent dual-family acceptance

Reviewed main f0b52199283ff6f238401d24213354aa3f499b1a. The existing exact antichain engine and recursive least-fixed-point solver support finite authored AND/OR routes; tga_level6's independent truth-table oracle runs only at <=10 reachable open leaves and <=100 reachable nodes. Larger reports still replay the same generator. This follow-up addresses independent completeness verification without changing any production package bytes, previous evidence schema, mathematical claim or compatibility alias.

## Verification argument

Let L be the finite set of open leaves, S a selected subset, and f(S) the least grounded forward closure's target truth. Externally established leaves and authored route sufficiency are assumptions. f is monotone, even with cycles: start only with external leaves and S, fire a rule when every premise has been derived, and never infer a cycle merely from itself.

A proposed completion C is sound if f(C) is true and inclusion-minimal if deleting any one member makes it false. A blocker B is sound if f(L minus B) is false and inclusion-minimal if restoring any one withheld leaf makes it true. Monotonicity makes these single-deletion/restoration checks sufficient. Each verified completion covers an upward region and each blocker a downward region; the regions cannot overlap because f has a unique truth value.

To establish completeness, seek S outside both regions. For each completion C, add a clause OR of negated leaf variables in C; for each blocker B, add a clause OR of positive leaf variables in B. A satisfying assignment avoids containing every completion and avoids withholding every blocker. If this CNF is unsatisfiable, the two verified regions exhaust all assignments. Every true assignment therefore contains a completion and every false assignment withholds a blocker; local minimality then implies both supplied families are exactly the inclusion-minimal families. An empty set contributes an empty clause; an empty family contributes no clauses. An ungrounded recursive target has completions [] and blockers [[]], a closed target the reverse. No proof of the authored mathematical routes follows.

The independent checker uses a premise-count queue for grounded closure, and deterministic iterative DPLL-style search with unit propagation for coverage; it imports neither production antichain nor hitting-set code. No external solver or paid service. All graph nodes/edges are validated including disconnected routes; duplicate premises are deduplicated semantically. Graph digest and target bind a packet to separately supplied graph and target; digests are not authenticity. Canonical sorted unique sets, explicit caller-controlled limits (node, edge, open leaves, certificate sets/literals, work, branches), no acceptance on exhaustion. Bounds are logical work and object counts, not a hard memory or wall-time sandbox. The default verifier bounds all open leaves including disconnected leaves at 512. Worst-case exponential search/output is unavoidable in general; no polynomial or unrestricted completeness claim.

## Acceptance experiment

Independent tools live outside the package payload to preserve the existing exact installed-import baseline. Existing engine is the producer; the new checker is an independent verification path, not a replacement for legacy reports. Unit tests include false and nonminimal certificates, missing families, duplicate leaves, graph binding, local budget exhaustion, recursive grounding, and a 64-leaf direct check. The deterministic suite checks seven authored Millennium models, 128 seeded acyclic and 128 recursive models with a separate exhaustive synchronous truth oracle, two 64-leaf sparse models, a 24-leaf dual-family case, a 2000-node dependency chain and grounded/ungrounded cycles. The suite retains every graph, certificate, replay result, scope and work counters. These are authored controls, not independent scientific benchmarks.

## 10/10 acceptance roadmap

| Dimension | Required evidence | Current phase |
| --- | --- | --- |
| Exact finite semantics | Independent soundness/minimality/completeness and recursive grounding | Implemented; CI pending |
| Adversarial robustness | Malformed, omitted, tampered certificates and bounded failure | Implemented; CI pending |
| Scale | Large sparse, deep and high-output families; explicit exhaustion behavior | Sparse/deep controls implemented; broader stress study open |
| Formal refinement | Kernel proof of verifier semantics and implementation correspondence | Open |
| Practical prioritization | Cost-aware interventions and independently adjudicated gap usefulness | Open |
| Scientific validation | External held-out models, comparator resource budgets, independent review | Open |
| Production acceptance | Security, licensing, usability, durable evidence and release governance | HOLD |

A perfect rating is not awarded by passing these controls. This is one concrete correctness improvement toward independently checkable finite TGA, not a new theorem or general proof-system certification. All existing formal and mathematical acceptance rules remain unchanged.
