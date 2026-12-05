# MATH-501 — Certified polynomial algebra

**Duration:** 4 weeks, suggested 8–12 hours/week. **Prerequisites:** proof (see [catalog](../catalog.json)).  
**Outcome:** Translate exact polynomial certificates and distinguish domain replay from kernel admission.

Read the [implementation and mathematical scope](../../../docs/portfolio/KERNEL_ALGEBRAIC.md) before the labs. Run from repository root:

```sh
python -m unittest discover -s tests -p 'test_kernel_algebraic.py' -v
```

The command checks software, not learner mastery. If a kernel test is skipped, record that fact; do not report it as replayed. For actual kernel work use the pinned Lean/Mathlib setup described in the linked source and preserve the exact theorem statement and checker output.

## Weekly labs

| Week | Topic | Assignment | Required submission |
|---|---|---|---|
| 1 | Polynomial normalization | Compute the expansion of (x+y)^2 and a rational-coefficient polynomial identity by hand; reproduce the normalized coefficients. | Coefficient table, hand derivation, independent calculation |
| 2 | Nonnegativity certificates | Construct a sum-of-squares certificate for x²+2xy+y² ≥ 0 and identify every premise of a constrained certificate. | Exact certificate, assumptions, polynomial identity |
| 3 | Kernel translation | Read the existing algebraic certificate translator and replay its regression; inspect the generated goal, and mutate one coefficient to test rejection. | Goal, certificate, negative-control log, pinned replay or explicit unavailable status |
| 4 | Sturm obligations | Isolate the real roots of x²−2 in rational intervals and compare the computation with the theorem obligations in the source. | Intervals, sign/variation evidence, remaining proof obligations |

## Practical examination

For a fresh quadratic chosen by the assessor, supply a nonnegativity proof or counterexample, exact translation, and a rejected tampered certificate. Explain why testing finitely many inputs is insufficient.

Use an instructor-selected unseen variant for the exam; the public worked regression is not a held-out assessment.

## Assessment

For each lab and the exam, a human assessor assigns 0–4 in each dimension: precision, reasoning, reproducibility, falsification, scope. Score 0 = absent/invalid, 1 = major defects, 2 = partial, 3 = substantially correct, 4 = precise and independently defensible. Recommended progression requires at least 16/20 **and** scope ≥ 3, plus explicit artifact reference, reviewer rationale and no unresolved critical defect. Failed or incomplete work is revised; preserve original attempts. Use the [private progression record](../PROGRESSION.md) to record the review; the software does not award a grade, prove mastery, verify reviewer identity or certify a theorem.

## Scope boundary

Retain exact source revisions, inputs, commands and results. Unavailable or failed replay is not a proof. The course teaches the documented supported methods, not arbitrary mathematical completeness or a Millennium Prize result.
