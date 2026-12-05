# MATH-507 — Autonomous theory formation

**Duration:** 4 weeks, suggested 8–12 hours/week. **Prerequisites:** math-503, math-504 (see [catalog](../catalog.json)).  
**Outcome:** Generalize checked examples, validate specialization and recognize unsupported semantic extrapolation.

Read the [implementation and mathematical scope](../../../docs/portfolio/THEORY_DISCOVERY.md) before the labs. Run from repository root:

```sh
python -m unittest discover -s tests -p 'test_theory_discovery.py' -v
```

The command checks software, not learner mastery. If a kernel test is skipped, record that fact; do not report it as replayed. For actual kernel work use the pinned Lean/Mathlib setup described in the linked source and preserve the exact theorem statement and checker output.

## Weekly labs

| Week | Topic | Assignment | Required submission |
|---|---|---|---|
| 1 | Structural generalization | Compare two exact theorem graphs, identify common structure and propose a scoped schema. | Source graphs, candidate and variable scopes |
| 2 | Specialization | Use an explicit checked term to recover both examples; demonstrate why two examples alone do not prove the schema. | Schema and specialization witnesses |
| 3 | Theory frontier | Exercise the persistent pair frontier; inspect verified hierarchy edges and an unresolved candidate. | Frontier history, edges and unresolved case |
| 4 | Dependent definitions | Study DEPENDENT_THEORY.md; distinguish typed inline definitions from global Lean declarations and audit a type-check failure. | Type, term, witness or rejection, limitations |

## Practical examination

Generalize fresh checked examples, demonstrate exact specialization or report why it fails, and explain which generalizations are not justified by the source examples.

Use an instructor-selected unseen variant for the exam; the public worked regression is not a held-out assessment.

## Assessment

For each lab and the exam, a human assessor assigns 0–4 in each dimension: precision, reasoning, reproducibility, falsification, scope. Score 0 = absent/invalid, 1 = major defects, 2 = partial, 3 = substantially correct, 4 = precise and independently defensible. Recommended progression requires at least 16/20 **and** scope ≥ 3, plus explicit artifact reference, reviewer rationale and no unresolved critical defect. Failed or incomplete work is revised; preserve original attempts. Use the [private progression record](../PROGRESSION.md) to record the review; the software does not award a grade, prove mastery, verify reviewer identity or certify a theorem.

## Scope boundary

Retain exact source revisions, inputs, commands and results. Unavailable or failed replay is not a proof. The course teaches the documented supported methods, not arbitrary mathematical completeness or a Millennium Prize result.
