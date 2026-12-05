# MATH-503 — Constructive witnesses and dependent strategies

**Duration:** 4 weeks, suggested 8–12 hours/week. **Prerequisites:** math-502 (see [catalog](../catalog.json)).  
**Outcome:** Build causal witnesses for alternating real quantifiers and independently check the exact game.

Read the [implementation and mathematical scope](../../../docs/portfolio/KERNEL_DEPENDENT_STRATEGIES.md) before the labs. Run from repository root:

```sh
python -m unittest discover -s tests -p 'test_kernel_dependent_strategies.py' -v
```

The command checks software, not learner mastery. If a kernel test is skipped, record that fact; do not report it as replayed. For actual kernel work use the pinned Lean/Mathlib setup described in the linked source and preserve the exact theorem statement and checker output.

## Weekly labs

| Week | Topic | Assignment | Required submission |
|---|---|---|---|
| 1 | Witnesses and quantifier order | Give witnesses for ∀x∃y, y=x and refute ∃y∀x, y=x. Draw the dependency order. | Exact propositions and two derivations |
| 2 | Polynomial implications | Study KERNEL_PARAMETER_WITNESSES.md; construct a guarded polynomial implication and test a missing guard. | Guard, certificate and negative control |
| 3 | Causal strategies | Replay dependent strategy tests, then inspect one candidate that uses only earlier variables; contrast a forbidden future-variable dependency. | Strategy table and validation trace |
| 4 | Positive and negative games | Derive a valid strategy or counterstrategy for a new small alternating game; state the synthesis grammar and any search limitation. | Strategy recipe, exact goal, kernel result or unresolved report |

## Practical examination

For two assessor-selected games with different quantifier orders, construct causal witnesses or counterstrategies and defend the exact proof boundary.

Use an instructor-selected unseen variant for the exam; the public worked regression is not a held-out assessment.

## Assessment

For each lab and the exam, a human assessor assigns 0–4 in each dimension: precision, reasoning, reproducibility, falsification, scope. Score 0 = absent/invalid, 1 = major defects, 2 = partial, 3 = substantially correct, 4 = precise and independently defensible. Recommended progression requires at least 16/20 **and** scope ≥ 3, plus explicit artifact reference, reviewer rationale and no unresolved critical defect. Failed or incomplete work is revised; preserve original attempts. Use the [private progression record](../PROGRESSION.md) to record the review; the software does not award a grade, prove mastery, verify reviewer identity or certify a theorem.

## Scope boundary

Retain exact source revisions, inputs, commands and results. Unavailable or failed replay is not a proof. The course teaches the documented supported methods, not arbitrary mathematical completeness or a Millennium Prize result.
