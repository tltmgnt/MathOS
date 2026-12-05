# MATH-505 — Persistent and distributed mathematical research

**Duration:** 4 weeks, suggested 8–12 hours/week. **Prerequisites:** math-503, math-504 (see [catalog](../catalog.json)).  
**Outcome:** Recover checkpointed research and exchange proof data without trusting remote status claims.

Read the [implementation and mathematical scope](../../../docs/portfolio/DISTRIBUTED_CAD.md) before the labs. Run from repository root:

```sh
python -m unittest discover -s tests -p 'test_distributed_cad.py' -v
```

The command checks software, not learner mastery. If a kernel test is skipped, record that fact; do not report it as replayed. For actual kernel work use the pinned Lean/Mathlib setup described in the linked source and preserve the exact theorem statement and checker output.

## Weekly labs

| Week | Topic | Assignment | Required submission |
|---|---|---|---|
| 1 | Persistent CAD | Read PERSISTENT_REAL_CAD.md and reconstruct a small projection/lifting frontier. | Frontier diagram, task identities and dependency ledger |
| 2 | Checkpoint recovery | Interrupt a small supported CAD computation and compare resumed output with a fresh computation. | Checkpoint, replay and discrepancy report |
| 3 | Distributed evidence | Run distributed CAD controls, inspect exact request identity and mutate a portable artifact. | Evidence bundle and failed tamper test |
| 4 | Authenticated proof exchange | Study COMPETITIVE_RESEARCH.md; use separate test stores and disposable worker keys to exercise signed exchange and replay. | Redacted request/response receipts and replay or unavailable report |

## Practical examination

Recover an interrupted task, reject a mismatched remote proof packet, and document the distinction between transport authentication and mathematical validity.

Use an instructor-selected unseen variant for the exam; the public worked regression is not a held-out assessment.

## Assessment

For each lab and the exam, a human assessor assigns 0–4 in each dimension: precision, reasoning, reproducibility, falsification, scope. Score 0 = absent/invalid, 1 = major defects, 2 = partial, 3 = substantially correct, 4 = precise and independently defensible. Recommended progression requires at least 16/20 **and** scope ≥ 3, plus explicit artifact reference, reviewer rationale and no unresolved critical defect. Failed or incomplete work is revised; preserve original attempts. Use the [private progression record](../PROGRESSION.md) to record the review; the software does not award a grade, prove mastery, verify reviewer identity or certify a theorem.

## Scope boundary

Retain exact source revisions, inputs, commands and results. Unavailable or failed replay is not a proof. The course teaches the documented supported methods, not arbitrary mathematical completeness or a Millennium Prize result.
