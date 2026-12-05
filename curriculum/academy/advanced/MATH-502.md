# MATH-502 — Real algebraic geometry and quantifier elimination

**Duration:** 4 weeks, suggested 8–12 hours/week. **Prerequisites:** math-501 (see [catalog](../catalog.json)).  
**Outcome:** Construct exact sign-cell classifications and distinguish univariate proof from multivariate CAD evidence.

Read the [implementation and mathematical scope](../../../docs/portfolio/KERNEL_UNIVARIATE_QE.md) before the labs. Run from repository root:

```sh
python -m unittest discover -s tests -p 'test_kernel_univariate_qe.py' -v
```

The command checks software, not learner mastery. If a kernel test is skipped, record that fact; do not report it as replayed. For actual kernel work use the pinned Lean/Mathlib setup described in the linked source and preserve the exact theorem statement and checker output.

## Weekly labs

| Week | Topic | Assignment | Required submission |
|---|---|---|---|
| 1 | Root isolation | Compare rational intervals isolating the real roots of x³−x; document endpoints and root completeness conditions. | Exact intervals and root-cover evidence |
| 2 | Boolean sign cells | Build the point/interval sign chart for x²−1 and decide ∃x, x²−1<0 and ∀x, x²−1≥0. | Sign chart, witnesses or counterexamples, Boolean evaluation |
| 3 | Quantified Lean replay | Run univariate QE regression and inspect the exact universal or existential goal. Mutate a decision or cell. | Replay receipt and rejection evidence |
| 4 | Parameters and CAD | Study PARAMETER_REAL_QE.md; compare a parameter classification of x²=a with a sample-only classification and state what is not kernel checked. | Parameter regions and assurance comparison |

## Practical examination

Classify a fresh univariate Boolean sign formula with all cells, prove or refute a quantified statement and explain what additional evidence would be required in multiple variables.

Use an instructor-selected unseen variant for the exam; the public worked regression is not a held-out assessment.

## Assessment

For each lab and the exam, a human assessor assigns 0–4 in each dimension: precision, reasoning, reproducibility, falsification, scope. Score 0 = absent/invalid, 1 = major defects, 2 = partial, 3 = substantially correct, 4 = precise and independently defensible. Recommended progression requires at least 16/20 **and** scope ≥ 3, plus explicit artifact reference, reviewer rationale and no unresolved critical defect. Failed or incomplete work is revised; preserve original attempts. Use the [private progression record](../PROGRESSION.md) to record the review; the software does not award a grade, prove mastery, verify reviewer identity or certify a theorem.

## Scope boundary

Retain exact source revisions, inputs, commands and results. Unavailable or failed replay is not a proof. The course teaches the documented supported methods, not arbitrary mathematical completeness or a Millennium Prize result.
