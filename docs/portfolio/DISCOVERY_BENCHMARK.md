# Synthetic discovery-transfer benchmark

Run from the repository root:

```sh
python -m remetheon.memory.discovery_benchmark --seed 1729 --output artifacts/discovery/transfer.json
python -m unittest discover -s tests -p 'test_discovery_benchmark.py' -v
```

A fresh database is trained on six finite GF(2) entailments. The frozen test
split has 30 distinct normalized statements, covering augmented trees, opposite
conclusions, missing premises, contradictory axioms, and disjoint-variable
problems. Exact cache hits do not count. Transfer remaps a verified proof's
selected axiom indices into a new target with the same conclusion; a target
consistency witness and registry replay are mandatory. Missing, stale or
quarantined supports cannot be used. Optional persistence records provenance.
The benchmark disables persistence and verifies that evaluation leaves training
memory unchanged.

Every baseline and transfer result is checked against a separate exhaustive
truth-table oracle and its emitted proof or countermodel is replayed. The report
contains corpus identity, seed, training export, problems, certificates, family
metrics and failure controls. Expected control counts are asserted in tests;
CI retains the generated report.

This is a designed synthetic split, not an independently held-out mathematical
corpus. Positive controls intentionally preserve proof support. The disjoint
family measures cold fallback, not successful generalization to new mathematics.
Search-call counts are not runtime or complexity measures: they exclude
training, proof replay, lookup and target consistency scans. The report includes
transfer template attempts and consistency assignments but does not claim
comparable total work or speedup. No mathematical novelty, general autonomous
discovery, external reproduction or P versus NP conclusion follows.
