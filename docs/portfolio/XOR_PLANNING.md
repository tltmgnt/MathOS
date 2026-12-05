# Bounded goal-directed mathematical planning

The optional prove_planned entry point selects checked XOR support rules from
the first 32 verified XOR record IDs (or an explicit candidate list).
It computes a backward relevance closure from a specified conclusion, then
executes a layered forward closure from actual target axioms. Intermediate
results carry original-row parity and provenance; cycles cannot manufacture
premises. Repeated rows cancel in GF(2). The final flattened certificate and
a consistent target assignment must pass the existing registry. Optional
persistence preserves the participating source IDs and quarantine behavior.

A failed, incomplete or exhausted plan falls back to the existing cold prover.
The search is not complete over arbitrary libraries or mathematical domains.
The bounds cover rule checks (4096 default maximum), depth (8 default, 32 max)
and candidate IDs, not all CPU, memory, replay or cold fallback cost.
Automatic selection is deterministic ID order, not a learned ranker.
Rules preserve exact variable names and right-hand sides; renamed planning
and new lemma generation are not integrated here.

```sh
python -m unittest discover -s tests -p 'test_xor_planner.py' -v
python -m remetheon.memory.planning_benchmark --seed 1729 --output artifacts/discovery/planning.json
```

The synthetic benchmark uses 12 training lemmas and 20 evaluation cases:
four three-stage chains and four each of missing premise, opposite conclusion,
inconsistent target and depth-limited controls. The last group intentionally
repeats the goals with a different resource policy. Expected four planned
hits are designed controls. All results are checked by the exhaustive oracle
and certificate replay. Frozen training memory, seed, corpus hash, evidence,
rule checks and cold calls are reported. No measured runtime improvement,
independently held-out research generality, mathematical novelty, external
replication or P versus NP conclusion is claimed.
