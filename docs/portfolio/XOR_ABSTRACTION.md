# Bounded mathematical abstraction and composition

The new opt-in XOR layer extracts the selected premise rows of a replayed
finite GF(2) certificate. It can compute a canonical support pattern under
injective variable renaming, returning no pattern if the permutation budget
is exhausted. Patterns are hints, not certified claims. The matcher searches
for an injective mapping that preserves the conclusion, premise multiplicity
and every right-hand-side bit. Unmapped or inconsistent targets fall back
to the existing cold prover.

Exact two-lemma composition substitutes a verified intermediate equation
into a second verified support, cancels repeated original rows in GF(2),
and checks the resulting certificate directly against actual target axioms.
No new assumptions are imported. All reused results require an independent
registry replay and a satisfying assignment to the target axioms. Optional
persistence records source dependencies, subject to existing quarantine.

```sh
python -m unittest discover -s tests -p 'test_xor_abstraction.py' -v
python -m remetheon.memory.abstraction_benchmark --seed 1729 --output artifacts/discovery/abstraction.json
```

The deterministic synthetic benchmark has two training statements and 26
test statements, including renamed, opposite-conclusion, missing-premise,
inconsistent and composition controls. It uses frozen memory, independent
exhaustive oracle classification and certificate replay. It reports full
evidence, mapping attempts and search-call counts. The expected seven reuse
hits are deliberately constructed positive controls, not a claim about
generalization to independent mathematical domains.

Limits: at most 32 explicit templates, at most 100,000 candidate mappings
per invocation, existing finite XOR variable and axiom caps. No claim of
runtime improvement, general graph isomorphism, arbitrary theorem abstraction,
cross-domain composition, mathematical novelty, external replication or
P versus NP resolution. Canonicalization is factorial in the support width
before its explicit cap; cold proof search and replay costs are separate.
