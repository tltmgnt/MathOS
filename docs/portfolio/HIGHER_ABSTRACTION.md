# Higher-order linear-support abstraction

Opt-in continuation of research metacognition (#354). The engine extracts
certificate-selected supports from replayed XOR records. For a list of
2..6 premise coefficient vectors, it computes all subsets with zero XOR,
then canonicalizes that binary dependency kernel under row permutation.
Equal kernels imply an isomorphism of the corresponding coefficient spans:
the linear map sending each source row to its matched target row is
well-defined because the dependency kernels agree, and is bijective
between the spans. This goes beyond variable renaming, but is not
equivalence of complete theories or affine solution sets.

The RHS bits are parameters: the conclusion is the XOR of all selected
premise coefficients and RHS bits. A source support is checked to sum
to its conclusion before inclusion. All target facts still require the
existing registry checker and an actual target consistency witness.
The schema does not import source premises as assumptions.

## Hierarchy and composition

The catalog groups by arity and rank, then exact canonical kernel,
then source record IDs. Multiple supports in one class share a
deterministic representative for instantiation. This is logical
catalog compression only; no records are deleted. The catalog is
reconstructed from replayed sources each call, and quarantine remains
effective.

Schema search enumerates bounded subsets of grounded equations and
matches their dependency kernel. It then composes verified intermediate
facts in layers, retaining original-row parity and source provenance.
Every accepted intermediate and final result is replayed against the
original target axioms. Only the final checked result may be admitted.
A failed search is not a countermodel. The optional SchemaOptimizer
preserves exact cache priority and uses the existing recursive or
metacognitive optimizer on failure. Schema-route work is reported
separately; it does not train the existing cost-aware route policy.

```python
from remetheon.memory.higher_abstraction import discover_schemas, SchemaOptimizer
from remetheon.memory.research_frontier import explore_frontier

catalog = discover_schemas(knowledge)
result = SchemaOptimizer(knowledge, metacognition=True).prove(problem)
report = explore_frontier(knowledge, seeds, schema_abstraction=True,
                          metacognition=True)
```

```sh
python -m unittest discover -s tests -p 'test_higher_abstraction.py' -v
python -m remetheon.memory.higher_abstraction_benchmark --output artifacts/discovery/higher-abstraction.json
```

Seven test methods and five paired synthetic controls check hierarchy
compression, transfer beyond renaming and RHS matching, two-stage
composition, intermediate replay, quarantine, limits, negative controls
and optional frontier integration. The comparison freezes verified
memory and uses an independent exhaustive oracle. These are configured
controls, not measured results or an external research holdout.

Limits: 32 source records, arity 2..6, up to 720 row permutations per
signature, 4096 distinct subset checks, four rounds, 64 grounded facts.
Search is greedy and may miss available proofs. Distinct grounded
equations are selected without replacement; repeated-premise schemas
may not instantiate. These limits do not bound total retrieval,
canonicalization, replay or fallback costs. Finite GF(2) only;
no cross-domain generalization, general theorem-schema synthesis,
storage savings, runtime speedup, mathematical novelty or P versus NP
conclusion is claimed.
