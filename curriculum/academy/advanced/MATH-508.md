# MATH-508 — Continuous adaptive research

**Duration:** 4 weeks, suggested 8–12 hours/week. **Prerequisites:** math-505, math-506, math-507 (see [catalog](../catalog.json)).  
**Outcome:** Operate the persistent prove/refute coordinator and audit search, restart, and proof admission.

Read the [implementation and mathematical scope](../../../docs/portfolio/CONTINUOUS_RESEARCH.md) before the labs. Run from repository root:

```sh
python -m unittest discover -s tests -p 'test_continuous_research.py' -v
```

The command checks software, not learner mastery. If a kernel test is skipped, record that fact; do not report it as replayed. For actual kernel work use the pinned Lean/Mathlib setup described in the linked source and preserve the exact theorem statement and checker output.

## Weekly labs

| Week | Topic | Assignment | Required submission |
|---|---|---|---|
| 1 | Campaign setup | Submit a small exact proposition using the documented coordinator and inspect both polarity task IDs. | Campaign identity, exact goals, dependency status |
| 2 | Fair scheduling | Use an explicit finite action budget for a lab run; inspect the order of local proof/refutation attempts. | History with unresolved outcomes retained |
| 3 | Resume and replay | Interrupt between actions, resume with the same store, and demonstrate checked-result stopping or honest unresolved state. | Two run receipts, replay audit and safety boundaries |
| 4 | Research feedback | Register a reviewed domain and exercise optional theory feedback; describe worker exchange and live-provider opt-in without starting an unlimited paid run. | Theory evidence or unresolved status, resource and privacy plan |

## Practical examination

Operate a new campaign with a finite lab budget, demonstrate restart, independently check any result, and defend the difference between no fixed total action ceiling and guaranteed termination.

Use an instructor-selected unseen variant for the exam; the public worked regression is not a held-out assessment.

## Assessment

For each lab and the exam, a human assessor assigns 0–4 in each dimension: precision, reasoning, reproducibility, falsification, scope. Score 0 = absent/invalid, 1 = major defects, 2 = partial, 3 = substantially correct, 4 = precise and independently defensible. Recommended progression requires at least 16/20 **and** scope ≥ 3, plus explicit artifact reference, reviewer rationale and no unresolved critical defect. Failed or incomplete work is revised; preserve original attempts. Use the [private progression record](../PROGRESSION.md) to record the review; the software does not award a grade, prove mastery, verify reviewer identity or certify a theorem.

## Scope boundary

Retain exact source revisions, inputs, commands and results. Unavailable or failed replay is not a proof. The course teaches the documented supported methods, not arbitrary mathematical completeness or a Millennium Prize result.
