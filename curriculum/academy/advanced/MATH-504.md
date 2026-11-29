# MATH-504 — Autonomous theorem discovery

**Duration:** 4 weeks, suggested 8–12 hours/week. **Prerequisites:** proof (see [catalog](../catalog.json)).  
**Outcome:** Use persistent adaptive proof search with verified memory and distinguish exhaustion from refutation.

Read the [implementation and mathematical scope](../../../docs/portfolio/ADAPTIVE_RESEARCH.md) before the labs. Run from repository root:

```sh
python -m unittest discover -s tests -p 'test_adaptive_research.py' -v
```

The command checks software, not learner mastery. If a kernel test is skipped, record that fact; do not report it as replayed. For actual kernel work use the pinned Lean/Mathlib setup described in the linked source and preserve the exact theorem statement and checker output.

## Weekly labs

| Week | Topic | Assignment | Required submission |
|---|---|---|---|
| 1 | Exact representation | Encode a small proposition and its negation in UMIR; compare their exact rendered goals. | Graphs, rendered goals, encoding audit |
| 2 | Proof memory | Replay a theorem record, inspect its dependencies and test a changed-goal rejection. | Record, dependency trace and rejection evidence |
| 3 | Adaptive search | Run reviewed strategies on a fresh goal and inspect attempt history, including exhaustion and deferment. | Attempt log and explanation of strategy ranking |
| 4 | Restart and learning | Checkpoint a search, reopen the store, compare history, and explain when retrying can help. | Before/after receipts and documented failure modes |

## Practical examination

Demonstrate a resumed search on a new goal, independently replay any admitted result, and explain why an unresolved search proves neither polarity.

Use an instructor-selected unseen variant for the exam; the public worked regression is not a held-out assessment.

## Assessment

For each lab and the exam, a human assessor assigns 0–4 in each dimension: precision, reasoning, reproducibility, falsification, scope. Score 0 = absent/invalid, 1 = major defects, 2 = partial, 3 = substantially correct, 4 = precise and independently defensible. Recommended progression requires at least 16/20 **and** scope ≥ 3, plus explicit artifact reference, reviewer rationale and no unresolved critical defect. Failed or incomplete work is revised; preserve original attempts. Use the [private progression record](../PROGRESSION.md) to record the review; the software does not award a grade, prove mastery, verify reviewer identity or certify a theorem.

## Scope boundary

Retain exact source revisions, inputs, commands and results. Unavailable or failed replay is not a proof. The course teaches the documented supported methods, not arbitrary mathematical completeness or a Millennium Prize result.
