# MATH-509 — Advanced Topological Gap Analysis

**Duration:** 4 weeks, suggested 8–12 hours/week. **Prerequisites:** topo406, math-504 (see [catalog](../catalog.json)).  
**Outcome:** Model evidence gates and minimal blocking sets without confusing logical dependencies with mathematical proofs.

Read the [implementation and mathematical scope](../../../docs/portfolio/COMPETITIVE_GAPS.md) before the labs. Run from repository root:

```sh
python -m unittest discover -s tests -p 'test_competitive_gaps.py' -v
```

The command checks software, not learner mastery. If a kernel test is skipped, record that fact; do not report it as replayed. For actual kernel work use the pinned Lean/Mathlib setup described in the linked source and preserve the exact theorem statement and checker output.

## Weekly labs

| Week | Topic | Assignment | Required submission |
|---|---|---|---|
| 1 | Dependency semantics | Use TOPOLOGICAL_GAP_ANALYSIS.md and an AND/OR graph to compute minimal completion sets by hand. | Graph, truth table and exact completion sets |
| 2 | Counterfactual analysis | Change one AND route to OR and compare the resulting minimal blockers; include a cyclic or unsupported route control. | Before/after model and rejected assumption |
| 3 | Evidence-gated readiness | Inspect competitive gap tests; distinguish local verified artifacts from missing independent evidence. | Gate inventory, exact evidence and open gates |
| 4 | Research application | Map one specialist bridge lemma to a Clay target without asserting the lemma implies the entire problem. | Dependency map, falsification test and transfer limits |

## Practical examination

Given an unseen dependency graph, compute and independently verify minimal completion sets and blockers, compare a simpler baseline, and reject an unsupported promotion.

Use an instructor-selected unseen variant for the exam; the public worked regression is not a held-out assessment.

## Assessment

For each lab and the exam, a human assessor assigns 0–4 in each dimension: precision, reasoning, reproducibility, falsification, scope. Score 0 = absent/invalid, 1 = major defects, 2 = partial, 3 = substantially correct, 4 = precise and independently defensible. Recommended progression requires at least 16/20 **and** scope ≥ 3, plus explicit artifact reference, reviewer rationale and no unresolved critical defect. Failed or incomplete work is revised; preserve original attempts. Use the [private progression record](../PROGRESSION.md) to record the review; the software does not award a grade, prove mastery, verify reviewer identity or certify a theorem.

## Scope boundary

Retain exact source revisions, inputs, commands and results. Unavailable or failed replay is not a proof. The course teaches the documented supported methods, not arbitrary mathematical completeness or a Millennium Prize result.
